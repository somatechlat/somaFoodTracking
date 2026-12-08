// SPDX-License-Identifier: Apache-2.0
/// Offline event queue — farm connectivity is unreliable; capture never blocks.
///
/// Mirrors the backend's transactional-outbox pattern (SFT-03 §3.2): each
/// queued event carries a stable `Idempotency-Key` so flushing after reconnection
/// is retry-safe (SFT-07 §2).
///
/// Hardening (architect findings F-15 and F-23):
///
///  * **No head-of-line blocking.** A permanently rejected entry (HTTP 4xx
///    except 408/429) is moved to the dead-letter list and the flush
///    continues with the next entry, FIFO for the rest. A transient failure
///    (5xx, 408, 429 or a network error) keeps its place at the head of the
///    queue and stops the flush, so retries preserve genealogy ordering.
///  * **Bounded, redacted storage.** The persisted queue is capped at
///    [SyncQueue.maxQueueLength] entries and sensitive KDE values are stripped
///    before anything is written to disk (see [redactEnvelope]).
import type { ApiClient} from '@soma/api-client';
import { ApiException } from '@soma/api-client';

import { SyncStorage } from './storage';

export type Envelope = Record<string, unknown>;

/// KDE keys whose values never touch persistent storage on the device.
///
/// Kept in lockstep with the backend redaction set
/// (`apps/portal/views.py::_REDACT_KEYS`, `apps/traceability/api/views.py`):
/// personal names and partner organization identities.
export const sensitiveKdeKeys: ReadonlySet<string> = new Set([
  'inspector_name',
  'supplier_name',
  'receiver_org',
  'transferring_org',
  'carrier',
  'exporter_id',
]);

/// Returns a replay-ready copy of [envelope] with sensitive KDE entries
/// removed.
///
/// **What is kept (everything replay needs):** `cte_type`, `occurred_at`,
/// `inputs`/`outputs` lots, `source`, and every non-sensitive KDE — the
/// genealogy structure and quantities survive an offline round-trip intact.
///
/// **What is removed:** the *keys* in [sensitiveKdeKeys] are deleted from
/// `kdes`, values included. Two honest consequences:
///
///  1. A replayed event no longer carries those KDEs. Where the server CTE
///     catalog requires one (e.g. `supplier_name` for `product_receiving`,
///     `inspector_name` for `quality_inspection`), the replay is rejected with
///     a 4xx and the entry lands in the dead-letter list — kept and
///     inspectable, never silently lost — and must be re-captured or completed
///     in the farm console. That is the price of not leaving partner and
///     personnel identities at rest on shared field devices (F-23).
///  2. Values are *deleted*, not replaced with placeholders such as
///     `[redacted]`: a placeholder written into a compliance record and later
///     replayed into the immutable chain would be fabricated data, which the
///     project forbids. An honest absence beats a fake fact.
///
/// Encryption was considered and rejected: without a platform keystore
/// dependency the key would have to sit next to the ciphertext in the same
/// on-device store on the same shared device — security theater.
export function redactEnvelope(envelope: Envelope): Envelope {
  const kdes = envelope['kdes'];
  if (kdes === null || typeof kdes !== 'object' || Array.isArray(kdes)) return envelope;
  const source = kdes as Envelope;
  const cleaned: Envelope = {};
  let removed = false;
  for (const [key, value] of Object.entries(source)) {
    if (sensitiveKdeKeys.has(key)) {
      removed = true;
      continue;
    }
    cleaned[key] = value;
  }
  if (!removed) return envelope;
  return { ...envelope, kdes: cleaned };
}

function asString(value: unknown): string {
  if (typeof value !== 'string') throw new TypeError('expected string');
  return value;
}

function asMap(value: unknown): Envelope {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) {
    throw new TypeError('expected map');
  }
  return value as Envelope;
}

function asDate(value: unknown): Date {
  const parsed = new Date(asString(value));
  if (Number.isNaN(parsed.getTime())) throw new TypeError('invalid date');
  return parsed;
}

function asInt(value: unknown): number {
  if (typeof value !== 'number' || !Number.isInteger(value)) throw new TypeError('expected int');
  return value;
}

export interface QueuedEventJson {
  idempotency_key: string;
  envelope: Envelope;
  queued_at: string;
}

export class QueuedEvent {
  readonly idempotencyKey: string;
  readonly envelope: Envelope;
  readonly queuedAt: Date;

  constructor(init: { idempotencyKey: string; envelope: Envelope; queuedAt: Date }) {
    this.idempotencyKey = init.idempotencyKey;
    this.envelope = init.envelope;
    this.queuedAt = init.queuedAt;
  }

  toJson(): QueuedEventJson {
    return {
      idempotency_key: this.idempotencyKey,
      envelope: this.envelope,
      queued_at: this.queuedAt.toISOString(),
    };
  }

  static fromJson(json: unknown): QueuedEvent {
    const map = asMap(json);
    return new QueuedEvent({
      idempotencyKey: asString(map['idempotency_key']),
      envelope: asMap(map['envelope']),
      queuedAt: asDate(map['queued_at']),
    });
  }

  /// Copy with the envelope passed through [redactEnvelope].
  redacted(): QueuedEvent {
    return new QueuedEvent({
      idempotencyKey: this.idempotencyKey,
      envelope: redactEnvelope(this.envelope),
      queuedAt: this.queuedAt,
    });
  }
}

/// One entry the API rejected permanently (client error). Kept for inspection
/// and manual recovery instead of being dropped or blocking the queue (F-15).
export class DeadLetterEntry {
  readonly event: QueuedEvent;
  readonly statusCode: number;

  /// Human-readable rejection reason from the API problem document.
  readonly reason: string;
  readonly deadLetteredAt: Date;

  constructor(init: {
    event: QueuedEvent;
    statusCode: number;
    reason: string;
    deadLetteredAt: Date;
  }) {
    this.event = init.event;
    this.statusCode = init.statusCode;
    this.reason = init.reason;
    this.deadLetteredAt = init.deadLetteredAt;
  }

  toJson(): Record<string, unknown> {
    return {
      event: this.event.toJson(),
      status_code: this.statusCode,
      reason: this.reason,
      dead_lettered_at: this.deadLetteredAt.toISOString(),
    };
  }

  static fromJson(json: unknown): DeadLetterEntry {
    const map = asMap(json);
    return new DeadLetterEntry({
      event: QueuedEvent.fromJson(map['event']),
      statusCode: asInt(map['status_code']),
      reason: map['reason'] === undefined || map['reason'] === null ? '' : asString(map['reason']),
      deadLetteredAt: asDate(map['dead_lettered_at']),
    });
  }
}

export interface SyncQueueOptions {
  storage?: SyncStorage;
}

export class SyncQueue {
  /// Maximum number of events persisted at once (F-23). Sized for a device
  /// that is offline for weeks of field capture, not forever: past this cap
  /// [enqueue] refuses new events (returns `false`) rather than silently
  /// evicting an older one — nothing leaves the queue unrecorded. A full queue
  /// means "reconnect before capturing more", surfaced to the user by the
  /// capture screen.
  static readonly maxQueueLength = 500;

  /// Maximum number of dead-letter entries persisted (F-15). When the list is
  /// full the *oldest* entry is evicted and the eviction counter is
  /// incremented, so eviction is counted and inspectable — never silent.
  static readonly maxDeadLetterLength = 100;

  private readonly storage: SyncStorage;

  constructor(storage: SyncStorage) {
    this.storage = storage;
  }

  static async load(options: SyncQueueOptions = {}): Promise<SyncQueue> {
    return new SyncQueue(options.storage ?? new SyncStorage());
  }

  private async read(): Promise<QueuedEvent[]> {
    const raw = await this.storage.readRaw(SyncStorage.queueKey);
    if (raw === null || raw === '') return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) throw new TypeError('expected list');
    return parsed.map((e) => QueuedEvent.fromJson(e).redacted());
  }

  private async write(items: QueuedEvent[]): Promise<void> {
    await this.storage.writeRaw(
      SyncStorage.queueKey,
      JSON.stringify(items.map((e) => e.redacted().toJson())),
    );
  }

  async pending(): Promise<QueuedEvent[]> {
    return this.read();
  }

  /// Append [event] at the tail (FIFO). The envelope is redacted before it is
  /// persisted (see [redactEnvelope]); the in-memory [event] is untouched.
  ///
  /// Returns `false` when the queue is at [maxQueueLength] capacity — the
  /// event is *not* stored and the caller must tell the user, instead of an
  /// older entry being silently evicted.
  async enqueue(event: QueuedEvent): Promise<boolean> {
    const items = await this.read();
    if (items.length >= SyncQueue.maxQueueLength) return false;
    await this.write([...items, event]);
    return true;
  }

  /// Entries permanently rejected by the API — inspectable for manual
  /// recovery. Nothing else ever removes them except the capped eviction
  /// counted in [deadLetterEvictedCount] or an explicit [clearDeadLetter].
  async deadLetter(): Promise<DeadLetterEntry[]> {
    return this.readDeadLetter();
  }

  /// How many dead-letter entries were evicted to respect
  /// [maxDeadLetterLength] since the list was last cleared. Exists so the cap
  /// never turns into a silent drop.
  async deadLetterEvictedCount(): Promise<number> {
    const doc = await this.deadLetterDoc();
    return (doc['evicted'] as number | undefined) ?? 0;
  }

  /// Explicitly discard every dead-lettered entry (and reset the eviction
  /// counter). The one user-initiated way entries leave the dead-letter list.
  async clearDeadLetter(): Promise<void> {
    await this.storage.removeRaw(SyncStorage.deadLetterKey);
  }

  /// Flush queued events in FIFO order. Delivered entries are removed.
  ///
  /// A permanently rejected entry (HTTP 4xx except 408/429) is moved to the
  /// dead-letter list and the flush continues with the next entry — one
  /// invalid event can no longer block the whole queue (F-15). A transient
  /// failure (5xx, 408, 429 or a network error) keeps the entry at the head of
  /// the queue and stops the flush, preserving order for the retry.
  ///
  /// Returns the number of events delivered.
  async flush(client: ApiClient): Promise<number> {
    const items = await this.read();
    const remaining = [...items];
    let delivered = 0;
    for (const item of items) {
      try {
        await client.postEvent(item.envelope, { idempotencyKey: item.idempotencyKey });
        remaining.shift();
        delivered++;
        await this.write(remaining);
      } catch (e) {
        if (!(e instanceof ApiException)) break; // network or undecodable response: transient, retry later
        if (!SyncQueue.isPermanent(e)) break; // keep order; retry on next connectivity change
        remaining.shift();
        await this.write(remaining);
        await this.addDeadLetter(
          new DeadLetterEntry({
            event: item,
            statusCode: e.statusCode,
            reason: [e.title, e.detail].filter((s) => s !== '').join(' — '),
            deadLetteredAt: new Date(),
          }),
        );
      }
    }
    return delivered;
  }

  /// Permanent = an HTTP client error the server will reject again on retry.
  /// 408 (timeout) and 429 (rate limit) are client errors but retryable.
  private static isPermanent(e: ApiException): boolean {
    return e.statusCode >= 400 && e.statusCode < 500 && e.statusCode !== 408 && e.statusCode !== 429;
  }

  private async deadLetterDoc(): Promise<Record<string, unknown>> {
    const raw = await this.storage.readRaw(SyncStorage.deadLetterKey);
    if (raw === null || raw === '') return { evicted: 0, entries: [] };
    return asMap(JSON.parse(raw));
  }

  private async readDeadLetter(): Promise<DeadLetterEntry[]> {
    const doc = await this.deadLetterDoc();
    const entries = doc['entries'];
    return (Array.isArray(entries) ? entries : []).map((e) => DeadLetterEntry.fromJson(e));
  }

  private async addDeadLetter(entry: DeadLetterEntry): Promise<void> {
    const doc = await this.deadLetterDoc();
    let evicted = (doc['evicted'] as number | undefined) ?? 0;
    const entries = [...(await this.readDeadLetter()), entry];
    while (entries.length > SyncQueue.maxDeadLetterLength) {
      entries.shift();
      evicted++;
    }
    await this.storage.writeRaw(
      SyncStorage.deadLetterKey,
      JSON.stringify({
        evicted,
        entries: entries.map((e) => e.toJson()),
      }),
    );
  }
}
