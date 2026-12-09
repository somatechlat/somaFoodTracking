# SPDX-License-Identifier: Apache-2.0
"""Generate `somafoodtracking/secrets.json` — the single source of secrets.

Standalone on purpose: no Django imports, runnable before the app exists.
Strong random values (`secrets.token_urlsafe`), file mode 0600, refuses to
overwrite an existing secrets file.

Usage:
    uv run python scripts/init_secrets.py [--path PATH]
        [--ai-key KEY] [--bridge-webhook URL]
        [--db-host H] [--db-port P] [--db-name N] [--db-user U] [--db-password PW]
        [--redis-url URL]

Without --ai-key / --bridge-webhook those values are empty strings (an empty
value is a valid secrets-file value; the settings layer has NO fallback).
"""
from __future__ import annotations

import argparse
import json
import os
import secrets as rng
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = REPO_ROOT / "somafoodtracking" / "secrets.json"


def build_secrets(args: argparse.Namespace) -> dict:
    return {
        "SECRET_KEY": rng.token_urlsafe(64),
        "DATABASE": {
            "HOST": args.db_host,
            "PORT": args.db_port,
            "NAME": args.db_name,
            "USER": args.db_user,
            "PASSWORD": args.db_password or rng.token_urlsafe(32),
        },
        "REDIS_URL": args.redis_url,
        "AI_API_KEY": args.ai_key,
        "BRIDGE_WEBHOOK_URL": args.bridge_webhook,
    }


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--path", default=str(DEFAULT_PATH), help="target secrets file")
    parser.add_argument("--ai-key", default="", help="SOMA AI (Agent Zero) API key")
    parser.add_argument("--bridge-webhook", default="", help="SomaBridge outbound webhook URL")
    parser.add_argument("--db-host", default="127.0.0.1", help="PostgreSQL host")
    parser.add_argument("--db-port", default="5432", help="PostgreSQL port")
    parser.add_argument("--db-name", default="somafoodtracking", help="PostgreSQL database")
    parser.add_argument("--db-user", default="somafoodtracking", help="PostgreSQL user")
    parser.add_argument("--db-password", default="", help="PostgreSQL password (default: random)")
    parser.add_argument("--redis-url", default="redis://localhost:6379/0", help="Redis URL")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    path = Path(args.path)
    if path.exists():
        print(
            f"REFUSED: {path} already exists — never overwrite a secrets file. "
            "Rotate individual values in place instead.",
            file=sys.stderr,
        )
        return 2
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(build_secrets(args), indent=2) + "\n"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(payload)
    os.chmod(path, 0o600)
    print(f"Secrets written to {path} (mode 0600). Keep it out of version control.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
