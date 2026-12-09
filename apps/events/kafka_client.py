# SPDX-License-Identifier: Apache-2.0
"""Real Kafka transport seam (docs/30 §3.1.1) — apache/kafka KRaft, confluent-kafka.

Client choice: **confluent-kafka** (librdkafka, the reference C client, actively
maintained by Confluent; wheels bundle librdkafka so no system package is
needed). It supports the production posture required by docs/30 §3.1.1:
`acks=all` + `enable.idempotence` producers and broker-ack driven delivery
reports. The alternative `kafka-python-ng` is a community fork with slower
maintenance and a pure-Python broker implementation.

Topic model (deliberate choice — ONE domain topic, not one per domain):
`soma.events` for all domain events and `soma.events.dlq` for dead letters,
with `event_type` in the headers and in the value envelope. Rationale:
  1. Per-tenant TOTAL order across all event types — docs/30 §2 requires
     "ordered partitions keyed by tenant/RUC"; one topic keeps a tenant's whole
     history (all event types, including cross-domain lot chains) in one ordered
     stream. Per-domain topics would interleave ordering domains.
  2. One retention policy, one replay path, one DLQ to inspect.
  3. A later split into `soma.events.<domain>` is a topic-mapping config change
     only: the envelope and headers already carry the domain/event_type.

Placement is explicit: the Kafka message KEY is the event id (the idempotency
key consumers dedupe on) while the PARTITION is derived from the tenant/RUC
partition key with a stable documented hash (`apps.events.dispatcher
.partition_for`) — so ordering stays per tenant and the message key stays the
dedup key (docs/30 §2/§3.2).
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from confluent_kafka import KafkaException, Producer
from confluent_kafka.admin import AdminClient
from confluent_kafka.cimpl import NewTopic

#: Client-side ceiling far above the broker's `message.max.bytes` so the BROKER
#: is the authority on oversize rejection. Oversized events dead-letter with the
#: payload preserved in the Postgres outbox row (never silently dropped).
MAX_MESSAGE_BYTES = 16 * 1024 * 1024


class PublishError(Exception):
    """A produce was not acknowledged by the broker (retried, then dead-lettered)."""


class KafkaUnavailable(PublishError):
    """The broker cannot be reached or the topic is not in cluster metadata."""


@dataclass(frozen=True)
class PublishedMessage:
    """Broker acknowledgement of one produced message."""

    topic: str
    partition: int
    offset: int | None
    partition_count: int


def partition_for(partition_key: str, partition_count: int) -> int:
    """Stable partition placement for a tenant/RUC partition key.

    Documented algorithm — sha256(partition_key), first 4 bytes big-endian,
    modulo the topic's partition count. Deterministic across processes and
    runs (never Python's randomized hash()), so one tenant always lands on the
    same partition and keeps per-tenant ordering. Changing this function moves
    tenants between partitions — treat it as an on-disk format.
    """
    if partition_count < 1:
        raise ValueError(f"partition_count must be >= 1, got {partition_count}")
    digest = hashlib.sha256(partition_key.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % partition_count


def build_producer(cfg: Mapping[str, Any]) -> Producer:
    """Idempotent, acks=all producer (docs/30 §3.1.1: no acknowledged write lost)."""
    return Producer(
        {
            "bootstrap.servers": str(cfg["KAFKA_BOOTSTRAP"]),
            "acks": "all",
            "enable.idempotence": True,
            "message.timeout.ms": int(cfg["KAFKA_MESSAGE_TIMEOUT_MS"]),
            "message.max.bytes": MAX_MESSAGE_BYTES,
        }
    )


def ensure_topics(cfg: Mapping[str, Any]) -> None:
    """Create the event topics explicitly with RF / min-ISR from env (idempotent).

    Replication is data-driven, never prose: SOMA_KAFKA_RF / SOMA_KAFKA_MIN_ISR
    are 1/1 on the dev machine and 3/2 in production (docs/30 §3.1.1).
    """
    try:
        admin = AdminClient(
            {
                "bootstrap.servers": str(cfg["KAFKA_BOOTSTRAP"]),
                "socket.timeout.ms": int(cfg["KAFKA_MESSAGE_TIMEOUT_MS"]),
            }
        )
        existing = admin.list_topics(timeout=2.0).topics
        wanted = [
            NewTopic(
                topic,
                num_partitions=int(cfg["KAFKA_TOPIC_PARTITIONS"]),
                replication_factor=int(cfg["KAFKA_RF"]),
                config={"min.insync.replicas": str(int(cfg["KAFKA_MIN_ISR"]))},
            )
            for topic in (str(cfg["KAFKA_EVENTS_TOPIC"]), str(cfg["KAFKA_DLQ_TOPIC"]))
            if topic not in existing
        ]
        if not wanted:
            return
        futures = admin.create_topics(wanted, request_timeout=10.0)
        for topic, future in futures.items():
            try:
                future.result()
            except KafkaException as exc:
                if "already exists" not in str(exc).lower():
                    raise KafkaUnavailable(f"cannot create topic {topic}: {exc}") from exc
    except KafkaException as exc:
        raise KafkaUnavailable(
            f"cannot ensure Kafka topics on {cfg['KAFKA_BOOTSTRAP']}: {exc}"
        ) from exc


def publish(
    cfg: Mapping[str, Any],
    *,
    topic: str,
    key: bytes,
    value: bytes,
    headers: Mapping[str, str],
    partition_key: str,
    producer: Producer | None = None,
) -> PublishedMessage:
    """Produce one message and return only after the BROKER acknowledged it.

    The partition is derived from `partition_key` (tenant/RUC); the message key
    is the caller's idempotency key. Raises PublishError when no ack arrives —
    callers must never treat an unacked message as published.
    """
    client = producer if producer is not None else build_producer(cfg)
    timeout_s = int(cfg["KAFKA_MESSAGE_TIMEOUT_MS"]) / 1000.0 + 5.0
    try:
        partition_count = _topic_partition_count(client, topic, timeout_s)
    except KafkaException as exc:
        raise KafkaUnavailable(f"Kafka metadata unavailable for topic {topic}: {exc}") from exc

    partition = partition_for(partition_key, partition_count)
    outcome: dict[str, Any] = {}

    def on_delivery(err, msg) -> None:
        outcome["err"] = err
        outcome["msg"] = msg

    try:
        client.produce(
            topic=topic,
            key=key,
            value=value,
            headers=[(k, v.encode("utf-8")) for k, v in headers.items()],
            partition=partition,
            on_delivery=on_delivery,
        )
    except (KafkaException, BufferError) as exc:
        raise PublishError(f"produce to {topic} rejected: {exc}") from exc

    remaining = client.flush(timeout_s)
    if remaining:
        raise PublishError(f"no broker ack for {topic}/{partition} within {timeout_s:.1f}s")
    err = outcome.get("err")
    if err is not None:
        raise PublishError(f"broker rejected produce to {topic}/{partition}: {err.str()}")
    msg = outcome.get("msg")
    offset = msg.offset() if msg is not None else None
    if producer is None:
        client.flush(1.0)
    return PublishedMessage(
        topic=topic, partition=partition, offset=offset, partition_count=partition_count
    )


def _topic_partition_count(producer: Producer, topic: str, timeout_s: float) -> int:
    meta = producer.list_topics(topic, timeout=timeout_s)
    topic_meta = meta.topics.get(topic)
    if topic_meta is None or topic_meta.error is not None or not topic_meta.partitions:
        raise KafkaUnavailable(f"topic {topic} not in cluster metadata")
    return len(topic_meta.partitions)
