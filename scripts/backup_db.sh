#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# G-SEC-04 — PostgreSQL backup for SomaFoodTracking (SFT-09 §9, SFT-16 A.8.13).
#
# Takes a plain-SQL pg_dump of the application database inside the
# `somafoodtracking-postgres` Docker container and writes a timestamped,
# gzip-compressed, checksummed dump to a backup directory.
#
# Credentials are read from the git-ignored `somafoodtracking/secrets.json`
# (DATABASE.{NAME,USER,PASSWORD}) and are NEVER printed or written to the dump
# name. The dump itself contains data, so treat backup files as
# "Business confidential" (SFT-09 §4) and store them accordingly.
#
# Usage:
#   scripts/backup_db.sh [--keep N]
#
# Environment (all optional):
#   SOMA_SECRETS_FILE   path to secrets.json   (default: <repo>/somafoodtracking/secrets.json)
#   SOMA_BACKUP_DIR     destination directory  (default: <repo>/backups)
#   SOMA_PG_CONTAINER   Postgres container     (default: somafoodtracking-postgres)
#   SOMA_BACKUP_KEEP    keep newest N dumps, delete older (0 = keep all, default: 0)
#
# Exit codes: 0 ok · 1 usage/config error · 2 dump or verification failed.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

SECRETS_FILE="${SOMA_SECRETS_FILE:-$REPO_ROOT/somafoodtracking/secrets.json}"
BACKUP_DIR="${SOMA_BACKUP_DIR:-$REPO_ROOT/backups}"
CONTAINER="${SOMA_PG_CONTAINER:-somafoodtracking-postgres}"
KEEP="${SOMA_BACKUP_KEEP:-0}"

while [ $# -gt 0 ]; do
  case "$1" in
    --keep) KEEP="${2:?--keep needs a number}"; shift 2 ;;
    -h|--help) sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; exit 1 ;;
  esac
done

case "$KEEP" in
  ''|*[!0-9]*) echo "ERROR: --keep must be a non-negative integer (got '$KEEP')" >&2; exit 1 ;;
esac

if [ ! -f "$SECRETS_FILE" ]; then
  echo "ERROR: secrets file not found: $SECRETS_FILE" >&2
  echo "       generate it with: uv run python scripts/init_secrets.py" >&2
  exit 1
fi

# --- Read DATABASE credentials (python JSON parsing; values never printed) ---
read_secret() {  # read_secret <KEY> -> value of DATABASE.<KEY>
  python3 - "$SECRETS_FILE" "$1" <<'PY'
import json, sys
try:
    print(json.load(open(sys.argv[1]))["DATABASE"][sys.argv[2]])
except Exception as exc:  # missing file/keys -> fail closed
    sys.stderr.write(f"ERROR: cannot read DATABASE.{sys.argv[2]} from {sys.argv[1]}: {exc}\n")
    sys.exit(1)
PY
}
DB_NAME="$(read_secret NAME)"
DB_USER="$(read_secret USER)"
DB_PASSWORD="$(read_secret PASSWORD)"

if ! docker exec "$CONTAINER" true >/dev/null 2>&1; then
  echo "ERROR: Docker container '$CONTAINER' is not running." >&2
  echo "       start it before backing up (see docs/03_SYSTEM_ARCHITECTURE.md)." >&2
  exit 1
fi

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR" 2>/dev/null || true

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="$BACKUP_DIR/${DB_NAME}_${STAMP}.sql.gz"

cleanup_partial() { rm -f "$OUT"; }
trap cleanup_partial ERR

echo "Backing up database '$DB_NAME' from container '$CONTAINER' -> $OUT"
docker exec -e PGPASSWORD="$DB_PASSWORD" "$CONTAINER" \
  pg_dump --username="$DB_USER" --dbname="$DB_NAME" \
          --no-owner --no-privileges --format=plain | gzip -n > "$OUT"
trap - ERR

# --- Verify the artifact before declaring success ---
gzip -t "$OUT" || { echo "ERROR: gzip integrity check failed for $OUT" >&2; exit 2; }
if command -v sha256sum >/dev/null 2>&1; then SHA="sha256sum"; else SHA="shasum -a 256"; fi
"$SHA" "$OUT" > "$OUT.sha256"
BYTES="$(wc -c < "$OUT" | tr -d ' ')"
DUMPED_AT="$(ls -l "$OUT" | awk '{print $6, $7, $8}')"

echo "OK: backup complete"
echo "  file:    $OUT"
echo "  size:    $BYTES bytes (gzip)"
echo "  sha256:  $(cut -d' ' -f1 < "$OUT.sha256")"
echo "  created: $DUMPED_AT"

# --- Optional retention: keep newest N, delete older (0 = keep everything) ---
if [ "$KEEP" -gt 0 ]; then
  i=0
  ls -1t "$BACKUP_DIR/${DB_NAME}"_*.sql.gz 2>/dev/null | while read -r old; do
    i=$((i + 1))
    if [ "$i" -gt "$KEEP" ]; then
      rm -f "$old" "$old.sha256"
      echo "  pruned:  $old (SOMA_BACKUP_KEEP=$KEEP)"
    fi
  done
fi

echo "Restore drill: scripts/restore_db.sh $OUT --target-db <scratch_db> --drop-existing"
