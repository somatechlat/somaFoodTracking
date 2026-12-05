// SPDX-License-Identifier: Apache-2.0
/// Offline queue hardening (F-15, F-23): dead-letter instead of head-of-line
/// blocking, transient failures keep FIFO for retry, sensitive KDEs never reach
/// persistent storage, and the queue stays bounded.
library;

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:soma_app/src/core/api/api_client.dart';
import 'package:soma_app/src/core/offline/sync_queue.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  QueuedEvent queued(String key, {Map<String, String>? kdes}) => QueuedEvent(
        idempotencyKey: key,
        envelope: {
          'cte_type': 'quality_inspection',
          'occurred_at': '2026-12-05T08:00:00Z',
          'kdes': kdes ?? {'inspection_date': '2026-12-05'},
          'inputs': [
            {'lot_ref': 'LOT-1', 'qty': 1, 'uom': 'unit'}
          ],
          'outputs': [
            {'lot_ref': 'LOT-2', 'qty': 1, 'uom': 'unit'}
          ],
          'source': {'system': 'mobile', 'model': 'capture_screen'},
        },
        queuedAt: DateTime.utc(2026, 12, 5, 8),
      );

  /// Mock transport keyed by `Idempotency-Key`; records the request order.
  /// Error statuses get a problem body, successes an `EventAccepted` body.
  MockClient mockClient(
    Map<String, int> statusByKey,
    List<String> requestOrder, {
    int defaultStatus = 200,
    bool networkError = false,
  }) =>
      MockClient((request) async {
        final key = request.headers['idempotency-key'] ?? '';
        requestOrder.add(key);
        if (networkError) {
          throw http.ClientException('simulated network failure');
        }
        final status = statusByKey[key] ?? defaultStatus;
        return http.Response(
          status >= 400
              ? '{"title": "Validation failed", "detail": "kde missing"}'
              : '{"event_id": "evt-$key", "status": "accepted"}',
          status,
        );
      });

  ApiClient client(MockClient transport) =>
      ApiClient(baseUrl: 'https://api.test/api/v1', httpClient: transport);

  group('F-15 — permanent failures dead-letter and the flush continues', () {
    test('a 4xx entry is dead-lettered and later entries still flush in FIFO order',
        () async {
      final queue = await SyncQueue.load();
      for (final key in ['k1', 'k2', 'k3', 'k4']) {
        expect(await queue.enqueue(queued(key)), isTrue);
      }
      final order = <String>[];
      final delivered =
          await queue.flush(client(mockClient({'k1': 400, 'k3': 422}, order)));

      expect(delivered, 2);
      expect(order, ['k1', 'k2', 'k3', 'k4']); // full FIFO, no skips
      expect(queue.pending, isEmpty);
      expect(queue.deadLetter.map((e) => e.event.idempotencyKey), ['k1', 'k3']);
      expect(queue.deadLetter.map((e) => e.statusCode), [400, 422]);
    });

    test('dead-letter entries are inspectable and only leave via explicit clear',
        () async {
      final queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      final order = <String>[];
      await queue.flush(client(mockClient({'k1': 400}, order)));

      final entry = queue.deadLetter.single;
      expect(entry.event.idempotencyKey, 'k1');
      expect(entry.statusCode, 400);
      expect(entry.reason, contains('Validation failed'));
      expect(entry.event.envelope['cte_type'], 'quality_inspection');

      await queue.clearDeadLetter();
      expect(queue.deadLetter, isEmpty);
    });
  });

  group('F-15 — transient failures stop the flush and keep FIFO for retry', () {
    test('a 5xx stops the flush and a later retry delivers in the original order',
        () async {
      final queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      await queue.enqueue(queued('k2'));
      final order = <String>[];

      expect(await queue.flush(client(mockClient({'k1': 503}, order))), 0);
      expect(order, ['k1']); // stopped after the first failure
      expect(queue.pending.map((e) => e.idempotencyKey), ['k1', 'k2']);
      expect(queue.deadLetter, isEmpty);

      final retryOrder = <String>[];
      expect(await queue.flush(client(mockClient({}, retryOrder))), 2);
      expect(retryOrder, ['k1', 'k2']); // retry preserves order
      expect(queue.pending, isEmpty);
    });

    test('a 429 stops the flush without dead-lettering', () async {
      final queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      await queue.enqueue(queued('k2'));
      final order = <String>[];

      expect(await queue.flush(client(mockClient({'k1': 429}, order))), 0);
      expect(order, ['k1']);
      expect(queue.pending.map((e) => e.idempotencyKey), ['k1', 'k2']);
      expect(queue.deadLetter, isEmpty);
    });

    test('a 408 stops the flush without dead-lettering', () async {
      final queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      final order = <String>[];

      expect(await queue.flush(client(mockClient({'k1': 408}, order))), 0);
      expect(queue.pending.map((e) => e.idempotencyKey), ['k1']);
      expect(queue.deadLetter, isEmpty);
    });

    test('a network error is transient: the flush stops and keeps every entry',
        () async {
      final queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      await queue.enqueue(queued('k2'));
      final order = <String>[];

      expect(
          await queue.flush(client(mockClient({}, order, networkError: true))), 0);
      expect(order, ['k1']);
      expect(queue.pending.map((e) => e.idempotencyKey), ['k1', 'k2']);
      expect(queue.deadLetter, isEmpty);
    });
  });

  group('F-15 — dead-letter list stays bounded but never silent', () {
    test('the dead-letter list is capped and eviction is counted', () async {
      final queue = await SyncQueue.load();
      final total = SyncQueue.maxDeadLetterLength + 5;
      for (var i = 0; i < total; i++) {
        await queue.enqueue(queued('k${i.toString().padLeft(3, '0')}'));
      }
      final order = <String>[];
      expect(
          await queue
              .flush(client(mockClient({}, order, defaultStatus: 400))),
          0);

      expect(queue.deadLetter.length, SyncQueue.maxDeadLetterLength);
      expect(queue.deadLetterEvictedCount, 5);
      expect(queue.deadLetter.first.event.idempotencyKey, 'k005'); // oldest evicted
      expect(queue.deadLetter.last.event.idempotencyKey, 'k104');
    });
  });

  group('F-23 — sensitive KDEs never reach persistent storage', () {
    test('sensitive KDEs are stripped at enqueue while replay keeps the rest',
        () async {
      final queue = await SyncQueue.load();
      await queue.enqueue(queued('k1', kdes: {
        'inspection_date': '2026-12-05',
        'quality_status': 'pass',
        'inspector_name': 'Jane Auditor',
        'supplier_name': 'Soma Farms',
        'receiver_org': 'CannaChain',
        'transferring_org': 'AgroSana',
        'carrier': 'FastFreight',
        'exporter_id': 'EXP-9',
      }));

      final stored = queue.pending.single.envelope;
      expect((stored['kdes'] as Map).keys.toSet(),
          {'inspection_date', 'quality_status'});
      // Everything else replay needs survives the round-trip.
      expect(stored['cte_type'], 'quality_inspection');
      expect(stored['occurred_at'], '2026-12-05T08:00:00Z');
      expect((stored['inputs'] as List).single['lot_ref'], 'LOT-1');
      expect((stored['outputs'] as List).single['lot_ref'], 'LOT-2');
    });

    test('sensitive KDE values never appear in the persisted bytes', () async {
      final queue = await SyncQueue.load();
      await queue.enqueue(queued('k1', kdes: {
        'inspection_date': '2026-12-05',
        'inspector_name': 'Jane Auditor',
        'supplier_name': 'Soma Farms',
        'receiver_org': 'CannaChain',
        'transferring_org': 'AgroSana',
        'carrier': 'FastFreight',
        'exporter_id': 'EXP-9',
      }));

      final prefs = await SharedPreferences.getInstance();
      final persisted =
          prefs.getKeys().map((k) => prefs.get(k).toString()).join('\n');
      for (final secret in [
        'Jane Auditor',
        'Soma Farms',
        'CannaChain',
        'AgroSana',
        'FastFreight',
        'EXP-9',
      ]) {
        expect(persisted, isNot(contains(secret)));
      }
      expect(persisted, contains('inspection_date')); // replay values kept
    });

    test('entries persisted before redaction are redacted when read', () async {
      final prefs = await SharedPreferences.getInstance();
      // Legacy v1 payload written before F-23 redaction existed.
      await prefs.setString(
          'soma_sync_queue_v1',
          '[{"idempotency_key":"k1","envelope":{"cte_type":"harvest",'
          '"kdes":{"supplier_name":"Soma Farms","harvest_date":"2026-12-01"}},'
          '"queued_at":"2026-12-05T08:00:00.000Z"}]');
      final queue = SyncQueue(prefs);

      expect(queue.pending.single.envelope['kdes'],
          {'harvest_date': '2026-12-01'});
    });
  });

  group('F-23 — the persisted queue stays bounded', () {
    test('the queue cap is enforced without evicting older entries', () async {
      final queue = await SyncQueue.load();
      var accepted = 0;
      for (var i = 0; i < SyncQueue.maxQueueLength + 5; i++) {
        if (await queue.enqueue(queued('k$i'))) accepted++;
      }

      expect(accepted, SyncQueue.maxQueueLength);
      expect(queue.pending.length, SyncQueue.maxQueueLength);
      // FIFO and honest: the oldest entries are kept, the newest refused —
      // nothing is silently evicted to make room.
      expect(queue.pending.first.idempotencyKey, 'k0');
      expect(queue.pending.last.idempotencyKey, 'k${SyncQueue.maxQueueLength - 1}');
    });
  });
}
