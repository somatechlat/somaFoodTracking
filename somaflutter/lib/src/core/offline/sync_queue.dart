// SPDX-License-Identifier: Apache-2.0
/// Offline event queue — farm connectivity is unreliable; capture never blocks.
///
/// Mirrors the backend's transactional-outbox pattern (SFT-03 §3.2): each
/// queued event carries a stable `Idempotency-Key` so flushing after reconnection
/// is retry-safe (SFT-07 §2).
library;

import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../api/api_client.dart';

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
}

class SyncQueue {
  SyncQueue(this._prefs);

  static const _storageKey = 'soma_sync_queue_v1';
  final SharedPreferences _prefs;

  static Future<SyncQueue> load() async =>
      SyncQueue(await SharedPreferences.getInstance());

  List<QueuedEvent> _read() {
    final raw = _prefs.getString(_storageKey);
    if (raw == null || raw.isEmpty) return const [];
    return (jsonDecode(raw) as List)
        .map((e) => QueuedEvent.fromJson((e as Map).cast<String, dynamic>()))
        .toList();
  }

  Future<void> _write(List<QueuedEvent> items) async {
    await _prefs.setString(
        _storageKey, jsonEncode(items.map((e) => e.toJson()).toList()));
  }

  List<QueuedEvent> get pending => _read();

  Future<void> enqueue(QueuedEvent event) async {
    final items = [..._read(), event];
    await _write(items);
  }

  /// Flush queued events in FIFO order. Stops at the first failure so ordering
  /// (and therefore genealogy order) is preserved; delivered items are removed.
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
      } catch (_) {
        break; // keep order; retry on next connectivity change
      }
    }
    return delivered;
  }
}
