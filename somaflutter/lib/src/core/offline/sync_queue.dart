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
///    except 408/429) is moved to the [SyncQueue.deadLetter] list and the flush
///    continues with the next entry, FIFO for the rest. A transient failure
///    (5xx, 408, 429 or a network error) keeps its place at the head of the
///    queue and stops the flush, so retries preserve genealogy ordering.
///  * **Bounded, redacted storage.** The persisted queue is capped at
///    [SyncQueue.maxQueueLength] entries and sensitive KDE values are stripped
///    before anything is written to disk (see [redactEnvelope]).
library;

import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../api/api_client.dart';

/// KDE keys whose values never touch persistent storage on the device.
///
/// Kept in lockstep with the backend redaction set
/// (`apps/portal/views.py::_REDACT_KEYS`, `apps/traceability/api/views.py`):
/// personal names and partner organization identities.
const sensitiveKdeKeys = {
  'inspector_name',
  'supplier_name',
  'receiver_org',
  'transferring_org',
  'carrier',
  'exporter_id',
};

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
///     a 4xx and the entry lands in the [SyncQueue.deadLetter] list — kept and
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
/// SharedPreferences store on the same shared device — security theater.
Map<String, dynamic> redactEnvelope(Map<String, dynamic> envelope) {
  final kdes = envelope['kdes'];
  if (kdes is! Map) return envelope;
  final cleaned = Map<String, dynamic>.from(kdes)
    ..removeWhere((key, _) => sensitiveKdeKeys.contains(key));
  if (cleaned.length == kdes.length) return envelope;
  return {...envelope, 'kdes': cleaned};
}

class QueuedEvent {
  const QueuedEvent({
    required this.idempotencyKey,
    required this.envelope,
    required this.queuedAt,
  });

  final String idempotencyKey;
  final Map<String, dynamic> envelope;
  final DateTime queuedAt;

  Map<String, dynamic> toJson() => {
        'idempotency_key': idempotencyKey,
        'envelope': envelope,
        'queued_at': queuedAt.toIso8601String(),
      };

  factory QueuedEvent.fromJson(Map<String, dynamic> json) => QueuedEvent(
        idempotencyKey: json['idempotency_key'] as String,
        envelope: (json['envelope'] as Map).cast<String, dynamic>(),
        queuedAt: DateTime.parse(json['queued_at'] as String),
      );

  /// Copy with the envelope passed through [redactEnvelope].
  QueuedEvent redacted() => QueuedEvent(
        idempotencyKey: idempotencyKey,
        envelope: redactEnvelope(envelope),
        queuedAt: queuedAt,
      );
}

/// One entry the API rejected permanently (client error). Kept for inspection
/// and manual recovery instead of being dropped or blocking the queue (F-15).
class DeadLetterEntry {
  const DeadLetterEntry({
    required this.event,
    required this.statusCode,
    required this.reason,
    required this.deadLetteredAt,
  });

  final QueuedEvent event;
  final int statusCode;

  /// Human-readable rejection reason from the API problem document.
  final String reason;
  final DateTime deadLetteredAt;

  Map<String, dynamic> toJson() => {
        'event': event.toJson(),
        'status_code': statusCode,
        'reason': reason,
        'dead_lettered_at': deadLetteredAt.toIso8601String(),
      };

  factory DeadLetterEntry.fromJson(Map<String, dynamic> json) => DeadLetterEntry(
        event: QueuedEvent.fromJson((json['event'] as Map).cast<String, dynamic>()),
        statusCode: json['status_code'] as int,
        reason: json['reason'] as String? ?? '',
        deadLetteredAt: DateTime.parse(json['dead_lettered_at'] as String),
      );
}

class SyncQueue {
  SyncQueue(this._prefs);

  /// Maximum number of events persisted at once (F-23). Sized for a device
  /// that is offline for weeks of field capture, not forever: past this cap
  /// [enqueue] refuses new events (returns `false`) rather than silently
  /// evicting an older one — nothing leaves the queue unrecorded. A full queue
  /// means "reconnect before capturing more", surfaced to the user by the
  /// capture screen.
  static const maxQueueLength = 500;

  /// Maximum number of dead-letter entries persisted (F-15). When the list is
  /// full the *oldest* entry is evicted and [deadLetterEvictedCount] is
  /// incremented, so eviction is counted and inspectable — never silent.
  static const maxDeadLetterLength = 100;

  static const _storageKey = 'soma_sync_queue_v1';
  static const _deadLetterKey = 'soma_sync_dead_letter_v1';
  final SharedPreferences _prefs;

  static Future<SyncQueue> load() async =>
      SyncQueue(await SharedPreferences.getInstance());

  List<QueuedEvent> _read() {
    final raw = _prefs.getString(_storageKey);
    if (raw == null || raw.isEmpty) return const [];
    return (jsonDecode(raw) as List)
        .map((e) => QueuedEvent.fromJson((e as Map).cast<String, dynamic>()).redacted())
        .toList();
  }

  Future<void> _write(List<QueuedEvent> items) async {
    await _prefs.setString(
        _storageKey, jsonEncode(items.map((e) => e.redacted().toJson()).toList()));
  }

  List<QueuedEvent> get pending => _read();

  /// Append [event] at the tail (FIFO). The envelope is redacted before it is
  /// persisted (see [redactEnvelope]); the in-memory [event] is untouched.
  ///
  /// Returns `false` when the queue is at [maxQueueLength] capacity — the
  /// event is *not* stored and the caller must tell the user, instead of an
  /// older entry being silently evicted.
  Future<bool> enqueue(QueuedEvent event) async {
    final items = _read();
    if (items.length >= maxQueueLength) return false;
    await _write([...items, event]);
    return true;
  }

  /// Entries permanently rejected by the API — inspectable for manual
  /// recovery. Nothing else ever removes them except the capped eviction
  /// counted in [deadLetterEvictedCount] or an explicit [clearDeadLetter].
  List<DeadLetterEntry> get deadLetter => _readDeadLetter();

  /// How many dead-letter entries were evicted to respect
  /// [maxDeadLetterLength] since the list was last cleared. Exists so the cap
  /// never turns into a silent drop.
  int get deadLetterEvictedCount => (_deadLetterDoc()['evicted'] as num?)?.toInt() ?? 0;

  /// Explicitly discard every dead-lettered entry (and reset the eviction
  /// counter). The one user-initiated way entries leave the dead-letter list.
  Future<void> clearDeadLetter() => _prefs.remove(_deadLetterKey);

  /// Flush queued events in FIFO order. Delivered entries are removed.
  ///
  /// A permanently rejected entry (HTTP 4xx except 408/429) is moved to the
  /// [deadLetter] list and the flush continues with the next entry — one
  /// invalid event can no longer block the whole queue (F-15). A transient
  /// failure (5xx, 408, 429 or a network error) keeps the entry at the head of
  /// the queue and stops the flush, preserving order for the retry.
  ///
  /// Returns the number of events delivered.
  Future<int> flush(ApiClient client) async {
    final items = _read();
    final remaining = [...items];
    var delivered = 0;
    for (final item in items) {
      try {
        await client.postEvent(item.envelope, idempotencyKey: item.idempotencyKey);
        remaining.removeAt(0);
        delivered++;
        await _write(remaining);
      } on ApiException catch (e) {
        if (!_isPermanent(e)) break; // keep order; retry on next connectivity change
        remaining.removeAt(0);
        await _write(remaining);
        await _addDeadLetter(DeadLetterEntry(
          event: item,
          statusCode: e.statusCode,
          reason: [e.title, e.detail].where((s) => s.isNotEmpty).join(' — '),
          deadLetteredAt: DateTime.now(),
        ));
      } catch (_) {
        break; // network or undecodable response: transient, retry later
      }
    }
    return delivered;
  }

  /// Permanent = an HTTP client error the server will reject again on retry.
  /// 408 (timeout) and 429 (rate limit) are client errors but retryable.
  static bool _isPermanent(ApiException e) =>
      e.statusCode >= 400 && e.statusCode < 500 && e.statusCode != 408 && e.statusCode != 429;

  Map<String, dynamic> _deadLetterDoc() {
    final raw = _prefs.getString(_deadLetterKey);
    if (raw == null || raw.isEmpty) return {'evicted': 0, 'entries': []};
    return jsonDecode(raw) as Map<String, dynamic>;
  }

  List<DeadLetterEntry> _readDeadLetter() => ((_deadLetterDoc()['entries'] as List?) ?? const [])
      .map((e) => DeadLetterEntry.fromJson((e as Map).cast<String, dynamic>()))
      .toList();

  Future<void> _addDeadLetter(DeadLetterEntry entry) async {
    final doc = _deadLetterDoc();
    var evicted = (doc['evicted'] as num?)?.toInt() ?? 0;
    final entries = [..._readDeadLetter(), entry];
    while (entries.length > maxDeadLetterLength) {
      entries.removeAt(0);
      evicted++;
    }
    await _prefs.setString(
        _deadLetterKey,
        jsonEncode({
          'evicted': evicted,
          'entries': entries.map((e) => e.toJson()).toList(),
        }));
  }
}
