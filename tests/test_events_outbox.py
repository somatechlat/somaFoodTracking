# SPDX-License-Identifier: Apache-2.0
"""Transactional outbox semantics (docs/30 §3.1.6) — real test Postgres, real Kafka.

Broker-dependent tests talk to the REAL Kafka named by SOMA_KAFKA_BOOTSTRAP
(default 127.0.0.1:9092). If no broker is running they SKIP LOUDLY with an
actionable message — they never fake a pass. The failure-path tests point the
dispatcher at a real (unreachable) endpoint and exercise the real client error
path: no stubs, no fake brokers.
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid
import warnings
from datetime import timedelta

import pytest
from django.conf import settings
from django.test import override_settings
from django.utils import timezone

from apps.events.dispatcher import (
    DispatchResult,
    backoff_seconds,
    dispatch_pending,
    message_key,
    partition_for,
)
from apps.events.models import OutboxEvent

BROKER_HINT = (
    "Start the real stack with `docker compose up -d sft-kafka` "
    "or point SOMA_KAFKA_BOOTSTRAP at a running broker."
)
UNREACHABLE = "127.0.0.1:1"  # real TCP endpoint that refuses connections


# --- helpers (synthetic data lives here, per the suite convention) ----------


def _cfg(**overrides: object) -> dict:
    cfg = dict(settings.SOMA_EVENTS)
    cfg.update(overrides)
    return cfg


def _bootstrap() -> str:
    return str(settings.SOMA_EVENTS["KAFKA_BOOTSTRAP"])


def _broker_reachable(bootstrap: str) -> bool:
    from confluent_kafka import KafkaException, Producer

    producer = Producer(
        {
            "bootstrap.servers": bootstrap,
            "socket.timeout.ms": 1000,
            "message.timeout.ms": 1000,
        }
    )
    try:
        producer.list_topics(timeout=2.0)
        return True
    except KafkaException:
        return False
    finally:
        producer.flush(1)


def _require_broker() -> str:
    bootstrap = _bootstrap()
    if not _broker_reachable(bootstrap):
        msg = f"LOUD SKIP — REAL KAFKA BROKER UNREACHABLE at {bootstrap}. {BROKER_HINT}"
        warnings.warn(msg, stacklevel=2)
        pytest.skip(msg)
    return bootstrap


def _consume_matching(bootstrap: str, topic: str, key: bytes, timeout_s: float = 25.0):
    """Read the REAL topic until the message with `key` shows up (new consumer group)."""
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


def kafka_partition_count(bootstrap: str, topic: str) -> int:
    from confluent_kafka import Producer

    producer = Producer({"bootstrap.servers": bootstrap, "socket.timeout.ms": 2000})
    try:
        meta = producer.list_topics(topic, timeout=5.0)
    finally:
        producer.flush(1)
    return len(meta.topics[topic].partitions)


def _emit(tenant=None, **overrides) -> OutboxEvent:
    fields = {
        "tenant": tenant,
        "ruc": "1790012345001",
        "aggregate_type": "lot",
        "aggregate_id": "LOT-001",
        "event_type": "farm.harvest.recorded",
        "payload": {"kg": 12.5},
        "headers": {"source": "pytest"},
        "occurred_at": timezone.now(),
        "event_id": None,
    }
    fields.update(overrides)
    return OutboxEvent.emit(**fields)


# --- emit: the single write path (rows only — the outbox guarantee) --------


def test_emit_writes_pending_row(db, tenant):
    event = _emit(tenant)
    row = OutboxEvent.objects.get(id=event.id)
    assert row.status == OutboxEvent.STATUS_PENDING
    assert row.attempts == 0
    assert row.published_at is None
    assert row.last_error == ""
    assert row.payload == {"kg": 12.5}
    assert row.headers == {"source": "pytest"}
    assert row.tenant_id == tenant.id
    assert row.ruc == "1790012345001"
    assert row.aggregate_type == "lot"
    assert row.aggregate_id == "LOT-001"
    assert row.event_type == "farm.harvest.recorded"
    assert row.occurred_at is not None


def test_emit_is_idempotent_on_event_id(db, tenant):
    event_id = uuid.uuid4()
    first = _emit(tenant, event_id=event_id)
    second = _emit(tenant, event_id=event_id, payload={"kg": 999.0})
    assert first.id == second.id == event_id
    assert OutboxEvent.objects.filter(id=event_id).count() == 1
    # First write wins: the idempotency key protects the recorded history.
    assert OutboxEvent.objects.get(id=event_id).payload == {"kg": 12.5}


# --- partition key derivation + idempotency key stability ------------------


def test_partition_key_derivation(db, tenant):
    event = _emit(tenant)
    assert event.partition_key == f"{tenant.id}/1790012345001"
    other = _emit(tenant, ruc="1790099999001", event_id=uuid.uuid4())
    assert other.partition_key != event.partition_key
    system = OutboxEvent.emit(
        tenant=None,
        ruc="",
        aggregate_type="platform",
        aggregate_id="SYS",
        event_type="platform.tick",
        payload={},
    )
    assert system.partition_key == "system/-"


def test_partition_for_is_stable_in_range_and_documented_algorithm():
    key = "tenant-1/1790012345001"
    # Documented algorithm: sha256(partition_key) big-endian, first 4 bytes, mod N.
    expected = int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:4], "big") % 3
    assert partition_for(key, 3) == expected
    assert partition_for(key, 3) == partition_for(key, 3)  # deterministic across calls
    for count in (1, 2, 3, 12):
        assert 0 <= partition_for(key, count) < count


def test_message_key_is_the_event_id_and_stable(db, tenant):
    event = _emit(tenant)
    assert message_key(event) == str(event.id).encode("utf-8")
    assert message_key(event) == message_key(event)
    again = OutboxEvent.emit(
        tenant=tenant,
        ruc="1790012345001",
        aggregate_type="lot",
        aggregate_id="LOT-001",
        event_type="farm.harvest.recorded",
        payload={"kg": 12.5},
        event_id=event.id,
    )
    assert message_key(again) == message_key(event)  # stable across republish


# --- retry policy: exponential backoff by attempts -------------------------


def test_backoff_is_exponential_by_attempts():
    assert backoff_seconds(1, 5.0) == 5.0
    assert backoff_seconds(2, 5.0) == 10.0
    assert backoff_seconds(3, 5.0) == 20.0
    assert backoff_seconds(4, 5.0) == 40.0


# --- dispatcher against the REAL broker -----------------------------------


def test_dispatcher_marks_published_on_broker_ack(db, tenant):
    bootstrap = _require_broker()
    event = _emit(tenant)
    with override_settings(SOMA_EVENTS=_cfg()):
        result = dispatch_pending()
    assert result == DispatchResult(published=1, retried=0, dead=0)
    row = OutboxEvent.objects.get(id=event.id)
    assert row.status == OutboxEvent.STATUS_PUBLISHED
    assert row.published_at is not None
    assert row.attempts == 1
    assert row.last_error == ""
    # The wire format is real: key = event id (idempotency key), event_type in
    # headers, partition derived from the tenant/RUC partition key.
    topic = str(settings.SOMA_EVENTS["KAFKA_EVENTS_TOPIC"])
    msg = _consume_matching(bootstrap, topic, message_key(event))
    headers = {k: _header_text(v) for k, v in (msg.headers() or [])}
    assert headers["event_type"] == "farm.harvest.recorded"
    assert headers["event_id"] == str(event.id)
    envelope = json.loads(_message_body(msg))
    assert envelope["event_id"] == str(event.id)
    assert envelope["payload"] == {"kg": 12.5}
    assert msg.partition() == partition_for(
        row.partition_key, kafka_partition_count(bootstrap, topic)
    )


def test_dispatcher_skips_non_due_rows(db, tenant):
    _require_broker()
    event = _emit(tenant)
    OutboxEvent.objects.filter(id=event.id).update(
        next_attempt_at=timezone.now() + timedelta(hours=1)
    )
    with override_settings(SOMA_EVENTS=_cfg()):
        result = dispatch_pending()
    assert result == DispatchResult(published=0, retried=0, dead=0)
    assert OutboxEvent.objects.get(id=event.id).status == OutboxEvent.STATUS_PENDING


# --- failure path (real client against a real unreachable endpoint) -------


def test_failed_publish_stays_pending_and_backs_off(db, tenant):
    cfg = _cfg(
        KAFKA_BOOTSTRAP=UNREACHABLE,
        KAFKA_MESSAGE_TIMEOUT_MS=1500,
        OUTBOX_MAX_ATTEMPTS=3,
        OUTBOX_BACKOFF_BASE_S=7.0,
    )
    event = _emit(tenant)
    before = timezone.now()
    with override_settings(SOMA_EVENTS=cfg):
        result = dispatch_pending()
    assert result == DispatchResult(published=0, retried=1, dead=0)
    row = OutboxEvent.objects.get(id=event.id)
    assert row.status == OutboxEvent.STATUS_PENDING  # no ack -> never published
    assert row.published_at is None
    assert row.attempts == 1
    assert row.last_error  # honest, human-readable cause
    assert row.next_attempt_at >= before + timedelta(seconds=7)  # exponential backoff


def test_dead_letter_after_max_attempts_keeps_the_record(db, tenant):
    cfg = _cfg(
        KAFKA_BOOTSTRAP=UNREACHABLE,
        KAFKA_MESSAGE_TIMEOUT_MS=1500,
        OUTBOX_MAX_ATTEMPTS=2,
        OUTBOX_BACKOFF_BASE_S=0.5,
    )
    event = _emit(tenant)
    with override_settings(SOMA_EVENTS=cfg):
        assert dispatch_pending() == DispatchResult(published=0, retried=1, dead=0)
        OutboxEvent.objects.filter(id=event.id).update(
            next_attempt_at=timezone.now() - timedelta(seconds=1)
        )
        result = dispatch_pending()
    assert result == DispatchResult(published=0, retried=0, dead=1)
    row = OutboxEvent.objects.get(id=event.id)
    assert row.status == OutboxEvent.STATUS_DEAD
    assert row.attempts == 2
    assert row.published_at is None
    assert row.last_error  # honest error record, nothing swallowed
    assert "DLQ publish failed" in row.last_error  # even the DLQ failure is recorded
    # Never silent loss: the full payload survives in the dead row.
    assert row.payload == {"kg": 12.5}


# --- dead-letter flow against the REAL broker -----------------------------


def _header_text(value: str | bytes | None) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return value or ""


def _message_body(msg) -> bytes:
    body = msg.value()
    assert body is not None
    return body


def test_dead_letter_message_lands_on_dlq_topic(db, tenant):
    """Real broker rejection (message over the broker's max size) -> dead -> DLQ."""
    bootstrap = _require_broker()
    event = _emit(tenant, payload={"blob": "x" * (4 * 1024 * 1024)})
    with override_settings(SOMA_EVENTS=_cfg(OUTBOX_MAX_ATTEMPTS=1)):
        result = dispatch_pending()
    assert result == DispatchResult(published=0, retried=0, dead=1)
    row = OutboxEvent.objects.get(id=event.id)
    assert row.status == OutboxEvent.STATUS_DEAD
    assert row.published_at is None  # broker never acked -> never marked published
    assert row.attempts == 1
    msg = _consume_matching(
        bootstrap, str(settings.SOMA_EVENTS["KAFKA_DLQ_TOPIC"]), message_key(event)
    )
    envelope = json.loads(_message_body(msg))
    assert envelope["event_id"] == str(event.id)
    assert envelope["event_type"] == "farm.harvest.recorded"
    assert envelope["partition_key"] == row.partition_key
    assert envelope["attempts"] == 1
    assert envelope["error"]
    assert envelope["payload_truncated"] is True  # oversize payload -> pointer, not copy
    assert envelope["outbox_ref"] == str(event.id)
    # The complete payload stays in the outbox row — nothing is silently lost.
    assert OutboxEvent.objects.get(id=event.id).payload == {"blob": "x" * (4 * 1024 * 1024)}
