# SPDX-License-Identifier: Apache-2.0
"""Transport integration — REAL Kafka, REAL MinIO (WORM), REAL Vault KV v2.

Every test here connects to the real services started by
`docker compose up -d sft-kafka sft-minio sft-vault` at env-configured
endpoints (default localhost). When a container is not running the test SKIPS
LOUDLY with an actionable message — it never fakes a pass. The fail-closed
tests always run: they exercise the real clients against real (unreachable or
unconfigured) endpoints and must error honestly.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
import warnings

import pytest
from django.conf import settings

from apps.events.dispatcher import partition_for
from apps.events.storage import (
    DeletionRejected,
    EvidenceIntegrityError,
    EvidenceStore,
    ObjectNotFound,
    ObjectOverwriteError,
    StorageConfigurationError,
    StorageUnavailable,
)
from apps.events.vault_client import (
    VaultClient,
    VaultConfigurationError,
    VaultUnavailable,
)

HINT = "Start the real stack with `docker compose up -d sft-kafka sft-minio sft-vault`."

# Dev defaults must match docker-compose.yml; every value is env-overridable.
DEV_S3_ENDPOINT = os.environ.get("SOMA_S3_ENDPOINT", "http://127.0.0.1:9000")
DEV_S3_KEY = os.environ.get("SOMA_S3_KEY", "sftminio")
DEV_S3_SECRET = os.environ.get("SOMA_S3_SECRET", "sftminio-dev-secret")
DEV_S3_BUCKET = os.environ.get("SOMA_S3_EVIDENCE_BUCKET", "sft-evidence")
DEV_VAULT_ADDR = os.environ.get("VAULT_ADDR", "http://127.0.0.1:8200")
DEV_VAULT_TOKEN = os.environ.get("VAULT_TOKEN", "sft-vault-dev-root")


# --- helpers ---------------------------------------------------------------


def _bootstrap() -> str:
    return str(settings.SOMA_EVENTS["KAFKA_BOOTSTRAP"])


def _loud_skip(what: str, where: str) -> None:
    msg = f"LOUD SKIP — {what} UNREACHABLE at {where}. {HINT} This test never fakes a pass."
    warnings.warn(msg, stacklevel=3)
    pytest.skip(msg)


def _require_broker() -> str:
    from confluent_kafka import KafkaException, Producer

    bootstrap = _bootstrap()
    producer = Producer({"bootstrap.servers": bootstrap, "socket.timeout.ms": 1000})
    try:
        producer.list_topics(timeout=2.0)
    except KafkaException:
        _loud_skip("REAL KAFKA BROKER", bootstrap)
    finally:
        producer.flush(1)
    return bootstrap


def _require_store() -> EvidenceStore:
    store = EvidenceStore(
        endpoint=DEV_S3_ENDPOINT,
        access_key=DEV_S3_KEY,
        secret_key=DEV_S3_SECRET,
        bucket=DEV_S3_BUCKET,
    )
    if not store.ping():
        _loud_skip("REAL MINIO (evidence store)", DEV_S3_ENDPOINT)
    return store


def _require_vault() -> VaultClient:
    client = VaultClient(addr=DEV_VAULT_ADDR, token=DEV_VAULT_TOKEN)
    if not client.ping():
        _loud_skip("REAL VAULT (KV v2)", DEV_VAULT_ADDR)
    return client


def _consume_matching(bootstrap: str, topic: str, key: bytes, timeout_s: float = 25.0):
    from confluent_kafka import Consumer

    consumer = Consumer(
        {
            "bootstrap.servers": bootstrap,
            "group.id": f"sft-test-{uuid.uuid4()}",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
    )
    consumer.subscribe([topic])
    found = None
    deadline = time.monotonic() + timeout_s
    try:
        while time.monotonic() < deadline:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                raise AssertionError(f"consumer error on {topic}: {msg.error()}")
            if msg.key() == key:
                found = msg
                break
    finally:
        consumer.close()
    assert found is not None, f"message {key!r} not seen on {topic} within {timeout_s}s"
    return found


# --- Kafka: produce + consume round-trip on the real broker ----------------


def test_kafka_produce_consume_round_trip():
    from apps.events import kafka_client

    bootstrap = _require_broker()
    cfg = dict(settings.SOMA_EVENTS)
    topic = str(cfg["KAFKA_EVENTS_TOPIC"])
    kafka_client.ensure_topics(cfg)  # explicit creation (RF / min-ISR from env)
    kafka_client.ensure_topics(cfg)  # idempotent

    partition_key = f"{uuid.uuid4()}/1790012345001"
    key = f"evt-{uuid.uuid4()}".encode()
    body = {"event_id": key.decode("utf-8"), "event_type": "test.round_trip", "kg": 1.5}
    value = json.dumps(body).encode("utf-8")

    sent = kafka_client.publish(
        cfg,
        topic=topic,
        key=key,
        value=value,
        headers={"event_type": "test.round_trip", "event_id": key.decode("utf-8")},
        partition_key=partition_key,
    )
    assert sent.topic == topic
    assert sent.partition == partition_for(partition_key, sent.partition_count)

    msg = _consume_matching(bootstrap, topic, key)
    assert msg.key() == key
    assert json.loads(_message_body(msg)) == body
    headers = {k: _header_text(v) for k, v in (msg.headers() or [])}
    assert headers["event_type"] == "test.round_trip"
    assert headers["event_id"] == key.decode("utf-8")
    assert msg.partition() == sent.partition  # tenant/RUC ordering placement


# --- MinIO: evidence store with versioning + object-lock WORM --------------


def test_minio_put_get_round_trip_with_recorded_sha256():
    store = _require_store()
    key = f"evidence/{uuid.uuid4()}/coa.bin"
    body = b"synthetic COA bytes " + str(uuid.uuid4()).encode("utf-8")
    stored = store.put(key, body, content_type="application/pdf", metadata={"source": "pytest"})
    assert stored.sha256 == hashlib.sha256(body).hexdigest()
    assert stored.size == len(body)
    assert stored.version_id
    assert store.get(key) == body
    assert store.get(key, version_id=stored.version_id) == body


def test_minio_versioning_preserves_prior_versions():
    store = _require_store()
    key = f"evidence/{uuid.uuid4()}/photo.jpg"
    v1 = store.put(key, b"first-bytes")
    v2 = store.put(key, b"second-bytes")
    assert v1.version_id != v2.version_id  # a new put is a new version, never a rewrite
    assert store.get(key) == b"second-bytes"
    assert store.get(key, version_id=v1.version_id) == b"first-bytes"  # WORM history kept


def test_minio_overwrite_rejected_when_forbidden():
    store = _require_store()
    key = f"evidence/{uuid.uuid4()}/factura.pdf"
    store.put(key, b"original", forbid_overwrite=True)
    with pytest.raises(ObjectOverwriteError):
        store.put(key, b"tampered", forbid_overwrite=True)
    assert store.get(key) == b"original"


def test_minio_object_lock_worm_rejects_version_delete():
    store = _require_store()
    key = f"evidence/{uuid.uuid4()}/worm.bin"
    v1 = store.put(key, b"immutable evidence")
    # Compliance-mode retention: deleting the stored version is refused by the store.
    with pytest.raises(DeletionRejected):
        store.delete(key, version_id=v1.version_id)
    assert store.get(key, version_id=v1.version_id) == b"immutable evidence"
    # A plain delete only adds a delete marker (new version); the evidence survives.
    marker = store.delete(key)
    assert marker
    with pytest.raises(ObjectNotFound):
        store.get(key)
    assert store.get(key, version_id=v1.version_id) == b"immutable evidence"


def test_minio_get_detects_corruption_via_recorded_sha256():
    store = _require_store()
    key = f"evidence/{uuid.uuid4()}/checksum.bin"
    body = b"well-formed evidence"
    store.put(key, body, metadata={"sha256": hashlib.sha256(body).hexdigest()})
    with pytest.raises(EvidenceIntegrityError):
        store.get(key, expect_sha256="0" * 64)


# --- Vault: KV v2 round-trip ----------------------------------------------


def test_vault_kv_v2_round_trip():
    client = _require_vault()
    path = f"tests/events-{uuid.uuid4()}"
    assert client.write(path, {"api_key": "synthetic-1"}) == 1
    assert client.read(path) == {"api_key": "synthetic-1"}
    assert client.write(path, {"api_key": "synthetic-2"}) == 2
    assert client.read(path) == {"api_key": "synthetic-2"}  # latest version
    assert client.read(path, version=1) == {"api_key": "synthetic-1"}  # history kept
    assert client.read(f"{path}-missing") is None


# --- fail-closed seams (always run — no infrastructure required) ----------


def test_storage_fail_closed_without_credentials():
    with pytest.raises(StorageConfigurationError):
        EvidenceStore(endpoint="http://127.0.0.1:9000", access_key="", secret_key="", bucket="b")


def test_storage_fail_closed_on_unreachable_store():
    store = EvidenceStore(
        endpoint="http://127.0.0.1:1", access_key="x", secret_key="y", bucket="sft-evidence"
    )
    with pytest.raises(StorageUnavailable):
        store.put("probe.bin", b"probe")


def test_vault_fail_closed_without_configuration():
    with pytest.raises(VaultConfigurationError):
        VaultClient(addr="", token="")


def _header_text(value: str | bytes | None) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return value or ""


def _message_body(msg) -> bytes:
    body = msg.value()
    assert body is not None
    return body


def test_vault_fail_closed_when_unreachable():
    client = VaultClient(addr="http://127.0.0.1:1", token="x", timeout=2.0)
    with pytest.raises(VaultUnavailable):
        client.read("probe")
