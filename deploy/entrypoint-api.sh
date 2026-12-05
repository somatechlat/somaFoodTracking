#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# sft-api entrypoint: migrate, collect static, serve ASGI.
set -e

echo "[sft-api] applying migrations…"
python manage.py migrate --noinput
echo "[sft-api] collecting static…"
python manage.py collectstatic --noinput >/dev/null 2>&1 || true

exec uvicorn somafoodtracking.asgi:application --host 0.0.0.0 --port 8000
