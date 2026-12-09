# SPDX-License-Identifier: Apache-2.0
"""MinIO evidence store (docs/30 §3.1.3/§3.4) — real S3 client (boto3).

The evidence bucket (`sft-evidence`) is bootstrapped with **versioning +
object-lock in COMPLIANCE mode**, i.e. a WORM store: a new put never destroys a
prior version, and deleting a stored version is refused by the store while its
retention runs. Evidence integrity is recorded as a sha256 computed HERE (never
caller-claimed) and verified on every read.

Fail-closed (SEC-SFT-06 / docs/30 §3.1.3): missing credentials or an
unreachable store raise an explicit error — there is no silent default and no
pretend-success.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

import boto3
from botocore.client import BaseClient
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError, EndpointConnectionError
from django.conf import settings


class StorageError(Exception):
    """Base class for evidence-store failures (always explicit, never silent)."""


class StorageConfigurationError(StorageError):
    """Missing endpoint/credentials — the store refuses to run on defaults."""


class StorageUnavailable(StorageError):
    """The object store cannot be reached."""


class ObjectOverwriteError(StorageError):
    """The store refused to overwrite an existing object."""


class DeletionRejected(StorageError):
    """The store refused the deletion (object-lock WORM retention)."""


class ObjectNotFound(StorageError):
    """No such object (or version) in the evidence bucket."""


class EvidenceIntegrityError(StorageError):
    """Downloaded bytes do not match the recorded/expected sha256."""


@dataclass(frozen=True)
class StoredObject:
    """The integrity record of one stored object version."""

    key: str
    version_id: str
    sha256: str
    size: int
    etag: str


class EvidenceStore:
    """Versioned, WORM-protected object store for lab COAs, facturas, photos."""

    def __init__(
        self,
        *,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        region: str = "us-east-1",
    ) -> None:
        if not endpoint or not access_key or not secret_key or not bucket:
            raise StorageConfigurationError(
                "S3 endpoint, access key, secret key and evidence bucket are required "
                "(fail-closed: the store runs on no defaults)"
            )
        self._bucket = bucket
        self._client: BaseClient = boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            config=Config(
                connect_timeout=5,
                read_timeout=30,
                retries={"max_attempts": 3},
                s3={"addressing_style": "path"},  # MinIO
            ),
        )

    @classmethod
    def from_settings(cls) -> EvidenceStore:
        cfg = settings.SOMA_EVENTS
        return cls(
            endpoint=str(cfg["S3_ENDPOINT"]),
            access_key=str(cfg["S3_KEY"]),
            secret_key=str(cfg["S3_SECRET"]),
            bucket=str(cfg["S3_EVIDENCE_BUCKET"]),
            region=str(cfg.get("S3_REGION", "us-east-1")),
        )

    def ping(self) -> bool:
        """Liveness: True when the store ANSWERS (auth errors still prove reachability)."""
        try:
            self._client.list_buckets()
            return True
        except ClientError:
            return True
        except BotoCoreError:
            return False

    def put(
        self,
        key: str,
        body: bytes,
        *,
        content_type: str = "application/octet-stream",
        metadata: dict[str, str] | None = None,
        forbid_overwrite: bool = False,
    ) -> StoredObject:
        """Store one object version and return its integrity record.

        The sha256 recorded in the object metadata is computed from `body` here.
        With `forbid_overwrite=True` the write is conditional (S3 If-None-Match)
        and an existing key is refused with ObjectOverwriteError.
        """
        sha256 = hashlib.sha256(body).hexdigest()
        meta = {str(k): str(v) for k, v in (metadata or {}).items()}
        meta["sha256"] = sha256
        params: dict = {
            "Bucket": self._bucket,
            "Key": key,
            "Body": body,
            "ContentType": content_type,
            "Metadata": meta,
        }
        if forbid_overwrite:
            params["IfNoneMatch"] = "*"
        try:
            resp = self._client.put_object(**params)
        except ClientError as exc:
            code = _error_code(exc)
            if code in ("PreconditionFailed", "ConditionalRequestConflict", "412"):
                raise ObjectOverwriteError(
                    f"refusing to overwrite existing object {key} ({code})"
                ) from exc
            raise StorageError(f"put {key} refused by the store: {code}: {exc}") from exc
        except (BotoCoreError, EndpointConnectionError) as exc:
            raise StorageUnavailable(f"evidence store unreachable during put {key}: {exc}") from exc
        return StoredObject(
            key=key,
            version_id=str(resp.get("VersionId") or ""),
            sha256=sha256,
            size=len(body),
            etag=str(resp.get("ETag", "")).strip('"'),
        )

    def get(
        self, key: str, *, version_id: str | None = None, expect_sha256: str | None = None
    ) -> bytes:
        """Read one object version and verify its integrity.

        The sha256 recorded at write time is always compared with the
        downloaded bytes; `expect_sha256` additionally checks against a hash the
        caller recorded elsewhere (e.g. in the event chain) — file substitution
        is detectable either way (docs/30 §3.4).
        """
        params: dict = {"Bucket": self._bucket, "Key": key}
        if version_id:
            params["VersionId"] = version_id
        try:
            resp = self._client.get_object(**params)
            body = resp["Body"].read()
        except ClientError as exc:
            code = _error_code(exc)
            if code in ("NoSuchKey", "NoSuchVersion", "NotFound", "404"):
                raise ObjectNotFound(
                    f"object {key} (version={version_id or 'latest'}) not found"
                ) from exc
            raise StorageError(f"get {key} refused by the store: {code}: {exc}") from exc
        except (BotoCoreError, EndpointConnectionError) as exc:
            raise StorageUnavailable(f"evidence store unreachable during get {key}: {exc}") from exc

        actual = hashlib.sha256(body).hexdigest()
        recorded = (resp.get("Metadata") or {}).get("sha256")
        if recorded and recorded != actual:
            raise EvidenceIntegrityError(
                f"object {key} sha256 mismatch: recorded {recorded}, downloaded {actual}"
            )
        if expect_sha256 is not None and expect_sha256.lower() != actual:
            raise EvidenceIntegrityError(
                f"object {key} sha256 mismatch: expected {expect_sha256}, downloaded {actual}"
            )
        return body

    def delete(self, key: str, *, version_id: str | None = None) -> str | None:
        """Delete one object version, or hide the key behind a delete marker.

        On the WORM bucket, deleting a version under compliance retention is
        REFUSED by the store — that refusal surfaces as DeletionRejected, never
        as a silent success. A plain delete (no `version_id`) creates a delete
        marker on the versioned bucket and returns its version id; the stored
        evidence versions survive untouched.
        """
        params: dict = {"Bucket": self._bucket, "Key": key}
        if version_id:
            params["VersionId"] = version_id
        try:
            resp = self._client.delete_object(**params)
        except ClientError as exc:
            code = _error_code(exc)
            if code in ("NoSuchKey", "NoSuchVersion", "NotFound", "404"):
                raise ObjectNotFound(
                    f"object {key} (version={version_id or 'latest'}) not found"
                ) from exc
            raise DeletionRejected(
                f"store refused deletion of {key} (version={version_id or 'delete marker'}): "
                f"{code}: {exc}"
            ) from exc
        except (BotoCoreError, EndpointConnectionError) as exc:
            raise StorageUnavailable(
                f"evidence store unreachable during delete {key}: {exc}"
            ) from exc
        return str(resp.get("VersionId") or "") or None


def _error_code(exc: ClientError) -> str:
    return str(exc.response.get("Error", {}).get("Code", ""))
