#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Bootstrap the WORM evidence bucket (docs/30 §3.1.3/§3.4): versioning +
# object-lock in COMPLIANCE mode. Runs once per start (sft-minio-init),
# idempotent: re-runs never weaken the lock — the default retention can only be
# set at bucket creation time in COMPLIANCE mode, so the lock is applied when
# the bucket is created.
set -e

ENDPOINT="${MINIO_ENDPOINT:-http://sft-minio:9000}"
BUCKET="${SOMA_S3_EVIDENCE_BUCKET:-sft-evidence}"
RETENTION="${SOMA_OBJECT_LOCK_RETENTION:-30d}"

mc alias set sft "$ENDPOINT" "$SOMA_S3_KEY" "$SOMA_S3_SECRET" >/dev/null

if mc stat "sft/$BUCKET" >/dev/null 2>&1; then
  echo "[sft-minio-init] bucket $BUCKET already exists — keeping its object-lock policy"
else
  # --with-lock enables object-lock (and with it versioning) at creation.
  mc mb --with-lock "sft/$BUCKET"
  echo "[sft-minio-init] created bucket $BUCKET with object-lock enabled"
fi

# Versioning on (idempotent) and COMPLIANCE default retention for every object.
mc version enable "sft/$BUCKET"
mc retention set --default COMPLIANCE "$RETENTION" "sft/$BUCKET"

echo "[sft-minio-init] $BUCKET ready: versioning on, object-lock COMPLIANCE, default retention $RETENTION"
