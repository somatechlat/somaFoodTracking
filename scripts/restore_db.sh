#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# G-SEC-04 — PostgreSQL restore for SomaFoodTracking (SFT-09 §9, SFT-16 A.8.13).
#
# Restores a dump produced by scripts/backup_db.sh (plain SQL, optionally gzipped)
# into a target database inside the `somafoodtracking-postgres` container.
#
# RESTORING OVER THE LIVE DATABASE DESTRUCTIVELY REPLACES IT. The script
# therefore refuses to target the live database (the NAME in secrets.json)
# unless --yes is given explicitly. For a restore DRILL use a scratch database:
#
#   scripts/restore_db.sh backups/<dump>.sql.gz --target-db somafoodtracking_restore_test --drop-existing
#
# Usage:
#   scripts/restore_db.sh <dump.sql.gz|dump.sql> [--target-db NAME] [--drop-existing] [--yes]
#
#   --target-db NAME   database to restore into (default: live NAME from secrets.json)
#   --drop-existing    drop the target database first if it exists (required to overwrite)
#   --yes              confirm destructive restore into the LIVE database
#
# Environment (all optional):
#   SOMA_SECRETS_FILE  path to secrets.json   (default: <repo>/somafoodtracking/secrets.json)
#   SOMA_PG_CONTAINER  Postgres container     (default: somafoodtracking-postgres)
#
# Exit codes: 0 ok · 1 usage/config error · 2 restore or verification failed.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

SECRETS_FILE="${SOMA_SECRETS_FILE:-$REPO_ROOT/somafoodtracking/secrets.json}"
CONTAINER="${SOMA_PG_CONTAINER:-somafoodtracking-postgres}"

DUMP_FILE=""
TARGET_DB=""
DROP_EXISTING=0
CONFIRM_LIVE=0

while [ $# -gt 0 ]; do
  case "$1" in
    --target-db) TARGET_DB="${2:?--target-db needs a name}"; shift 2 ;;
    --drop-existing) DROP_EXISTING=1; shift ;;
    --yes) CONFIRM_LIVE=1; shift ;;
    -h|--help) sed -n '2,28p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "ERROR: unknown option: $1" >&2; exit 1 ;;
    *) DUMP_FILE="$1"; shift ;;
  esac
done

if [ -z "$DUMP_FILE" ] || [ ! -f "$DUMP_FILE" ]; then
  echo "ERROR: dump file required and must exist (got: '${DUMP_FILE:-<none>}')" >&2
  echo "usage: scripts/restore_db.sh <dump.sql.gz|dump.sql> [--target-db NAME] [--drop-existing] [--yes]" >&2
  exit 1
fi

if [ ! -f "$SECRETS_FILE" ]; then
  echo "ERROR: secrets file not found: $SECRETS_FILE" >&2
  exit 1
fi

# --- Read DATABASE credentials (python JSON parsing; values never printed) ---
read_secret() {  # read_secret <KEY> -> value of DATABASE.<KEY>
  python3 - "$SECRETS_FILE" "$1" <<'PY'
import json, sys
try:
    print(json.load(open(sys.argv[1]))["DATABASE"][sys.argv[2]])
except Exception as exc:
    sys.stderr.write(f"ERROR: cannot read DATABASE.{sys.argv[2]} from {sys.argv[1]}: {exc}\n")
    sys.exit(1)
PY
}
DB_NAME="$(read_secret NAME)"
DB_USER="$(read_secret USER)"
DB_PASSWORD="$(read_secret PASSWORD)"

TARGET_DB="${TARGET_DB:-$DB_NAME}"

if ! docker exec "$CONTAINER" true >/dev/null 2>&1; then
  echo "ERROR: Docker container '$CONTAINER' is not running." >&2
  exit 1
fi

run_psql() {  # run_psql <db> <sql> -> query output
  docker exec -e PGPASSWORD="$DB_PASSWORD" "$CONTAINER" \
    psql -v ON_ERROR_STOP=1 -q -U "$DB_USER" -d "$1" -Atc "$2"
}

# --- Safety gate for the live database ---
if [ "$TARGET_DB" = "$DB_NAME" ] && [ "$CONFIRM_LIVE" -ne 1 ]; then
  echo "ERROR: target database '$TARGET_DB' is the LIVE database." >&2
  echo "       A restore replaces all data in it. Re-run with --yes to confirm," >&2
  echo "       or use --target-db <scratch_db> for a restore drill." >&2
  exit 1
fi

EXISTS="$(run_psql postgres "SELECT 1 FROM pg_database WHERE datname='$TARGET_DB'" || true)"
if [ -n "$EXISTS" ]; then
  if [ "$DROP_EXISTING" -ne 1 ]; then
    echo "ERROR: target database '$TARGET_DB' already exists." >&2
    echo "       Re-run with --drop-existing to drop and recreate it." >&2
    exit 1
  fi
  echo "Dropping existing database '$TARGET_DB' ..."
  run_psql postgres "DROP DATABASE IF EXISTS \"$TARGET_DB\" WITH (FORCE)"
fi

echo "Creating empty database '$TARGET_DB' (owner: '$DB_USER') ..."
run_psql postgres "CREATE DATABASE \"$TARGET_DB\" OWNER \"$DB_USER\""

echo "Restoring $DUMP_FILE -> '$TARGET_DB' ..."
case "$DUMP_FILE" in
  *.gz) DECOMPRESS="gzip -c -d" ;;
  *)    DECOMPRESS="cat" ;;
esac
# shellcheck disable=SC2086  # DECOMPRESS is a fixed two-word command
$DECOMPRESS "$DUMP_FILE" | docker exec -i -e PGPASSWORD="$DB_PASSWORD" "$CONTAINER" \
  psql -v ON_ERROR_STOP=1 -q -U "$DB_USER" -d "$TARGET_DB" >/dev/null

# --- Post-restore verification summary ---
TABLES="$(run_psql "$TARGET_DB" "SELECT count(*) FROM information_schema.tables WHERE table_schema='public'")"
EVENTS="$(run_psql "$TARGET_DB" "SELECT count(*) FROM traceability_event" 2>/dev/null || echo 'n/a')"
TENANTS="$(run_psql "$TARGET_DB" "SELECT count(*) FROM core_tenant" 2>/dev/null || echo 'n/a')"

echo "OK: restore complete"
echo "  dump:    $DUMP_FILE"
echo "  target:  $TARGET_DB (container: $CONTAINER)"
echo "  tables:  $TABLES"
echo "  rows:    traceability_event=$EVENTS core_tenant=$TENANTS"
if [ "$TARGET_DB" != "$DB_NAME" ]; then
  echo "Drill cleanup: drop the scratch DB when done:"
  echo "  docker exec $CONTAINER psql -U $DB_USER -d postgres -c 'DROP DATABASE \"$TARGET_DB\" WITH (FORCE)'"
fi
