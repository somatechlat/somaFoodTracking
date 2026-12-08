// SPDX-License-Identifier: Apache-2.0
/// Offline queue hardening (F-15, F-23): dead-letter instead of head-of-line
/// blocking, transient failures keep FIFO for retry, sensitive KDEs never reach
/// persistent storage, and the queue stays bounded.
import 'fake-indexeddb/auto';

import { IDBFactory } from 'fake-indexeddb';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiClient } from '@soma/api-client';

import { QueuedEvent, SyncQueue, SyncStorage, type Envelope } from '../src/index';

describe('sync queue', () => {
  beforeEach(() => {
    // Fresh isolated IndexedDB per test (the mock-platform fixture).
    vi.stubGlobal('indexedDB', new IDBFactory());
  });

  function queued(key: string, kdes?: Record<string, unknown>): QueuedEvent {
    return new QueuedEvent({
      idempotencyKey: key,
      envelope: {
        cte_type: 'quality_inspection',
        occurred_at: '2026-12-05T08:00:00Z',
        kdes: kdes ?? { inspection_date: '2026-12-05' },
        inputs: [{ lot_ref: 'LOT-1', qty: 1, uom: 'unit' }],
        outputs: [{ lot_ref: 'LOT-2', qty: 1, uom: 'unit' }],
        source: { system: 'mobile', model: 'capture_screen' },
      } satisfies Envelope,
      queuedAt: new Date(Date.UTC(2026, 11, 5, 8)),
    });
  }

  /// Mock transport keyed by `Idempotency-Key`; records the request order.
  /// Error statuses get a problem body, successes an `EventAccepted` body.
  function mockClient(
    statusByKey: Record<string, number>,
    requestOrder: string[],
    opts: { defaultStatus?: number; networkError?: boolean } = {},
  ): typeof fetch {
    const { defaultStatus = 200, networkError = false } = opts;
    return async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const key = new Request(input, init).headers.get('idempotency-key') ?? '';
      requestOrder.push(key);
      if (networkError) {
        throw new TypeError('simulated network failure');
      }
      const status = statusByKey[key] ?? defaultStatus;
      return new Response(
        status >= 400
          ? '{"title": "Validation failed", "detail": "kde missing"}'
          : `{"event_id": "evt-${key}", "status": "accepted"}`,
        { status },
      );
    };
  }

  function client(transport: typeof fetch): ApiClient {
    return new ApiClient({ baseUrl: 'https://api.test/api/v1', fetch: transport });
  }

  describe('F-15 — permanent failures dead-letter and the flush continues', () => {
    it('a 4xx entry is dead-lettered and later entries still flush in FIFO order', async () => {
      const queue = await SyncQueue.load();
      for (const key of ['k1', 'k2', 'k3', 'k4']) {
        expect(await queue.enqueue(queued(key))).toBe(true);
      }
      const order: string[] = [];
      const delivered = await queue.flush(client(mockClient({ k1: 400, k3: 422 }, order)));

      expect(delivered).toBe(2);
      expect(order).toEqual(['k1', 'k2', 'k3', 'k4']); // full FIFO, no skips
      expect(await queue.pending()).toEqual([]);
      expect((await queue.deadLetter()).map((e) => e.event.idempotencyKey)).toEqual(['k1', 'k3']);
      expect((await queue.deadLetter()).map((e) => e.statusCode)).toEqual([400, 422]);
    });

    it('dead-letter entries are inspectable and only leave via explicit clear', async () => {
      const queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      const order: string[] = [];
      await queue.flush(client(mockClient({ k1: 400 }, order)));

      const dead = await queue.deadLetter();
      expect(dead).toHaveLength(1);
      const entry = dead[0];
      expect(entry.event.idempotencyKey).toBe('k1');
      expect(entry.statusCode).toBe(400);
      expect(entry.reason).toContain('Validation failed');
      expect(entry.event.envelope['cte_type']).toBe('quality_inspection');

      await queue.clearDeadLetter();
      expect(await queue.deadLetter()).toEqual([]);
    });
  });

  describe('F-15 — transient failures stop the flush and keep FIFO for retry', () => {
    it('a 5xx stops the flush and a later retry delivers in the original order', async () => {
      const queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      await queue.enqueue(queued('k2'));
      const order: string[] = [];

      expect(await queue.flush(client(mockClient({ k1: 503 }, order)))).toBe(0);
      expect(order).toEqual(['k1']); // stopped after the first failure
      expect((await queue.pending()).map((e) => e.idempotencyKey)).toEqual(['k1', 'k2']);
      expect(await queue.deadLetter()).toEqual([]);

      const retryOrder: string[] = [];
      expect(await queue.flush(client(mockClient({}, retryOrder)))).toBe(2);
      expect(retryOrder).toEqual(['k1', 'k2']); // retry preserves order
      expect(await queue.pending()).toEqual([]);
    });

    it('a 429 stops the flush without dead-lettering', async () => {
      const queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      await queue.enqueue(queued('k2'));
      const order: string[] = [];

      expect(await queue.flush(client(mockClient({ k1: 429 }, order)))).toBe(0);
      expect(order).toEqual(['k1']);
      expect((await queue.pending()).map((e) => e.idempotencyKey)).toEqual(['k1', 'k2']);
      expect(await queue.deadLetter()).toEqual([]);
    });

    it('a 408 stops the flush without dead-lettering', async () => {
      const queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      const order: string[] = [];

      expect(await queue.flush(client(mockClient({ k1: 408 }, order)))).toBe(0);
      expect((await queue.pending()).map((e) => e.idempotencyKey)).toEqual(['k1']);
      expect(await queue.deadLetter()).toEqual([]);
    });

    it('a network error is transient: the flush stops and keeps every entry', async () => {
      const queue = await SyncQueue.load();
      await queue.enqueue(queued('k1'));
      await queue.enqueue(queued('k2'));
      const order: string[] = [];

      expect(await queue.flush(client(mockClient({}, order, { networkError: true })))).toBe(0);
      expect(order).toEqual(['k1']);
      expect((await queue.pending()).map((e) => e.idempotencyKey)).toEqual(['k1', 'k2']);
      expect(await queue.deadLetter()).toEqual([]);
    });
  });

  describe('F-15 — dead-letter list stays bounded but never silent', () => {
    it('the dead-letter list is capped and eviction is counted', async () => {
      const queue = await SyncQueue.load();
      const total = SyncQueue.maxDeadLetterLength + 5;
      for (let i = 0; i < total; i++) {
        await queue.enqueue(queued(`k${String(i).padStart(3, '0')}`));
      }
      const order: string[] = [];
      expect(await queue.flush(client(mockClient({}, order, { defaultStatus: 400 })))).toBe(0);

      const dead = await queue.deadLetter();
      expect(dead.length).toBe(SyncQueue.maxDeadLetterLength);
      expect(await queue.deadLetterEvictedCount()).toBe(5);
      expect(dead[0].event.idempotencyKey).toBe('k005'); // oldest evicted
      expect(dead[dead.length - 1].event.idempotencyKey).toBe('k104');
    });
  });

  describe('F-23 — sensitive KDEs never reach persistent storage', () => {
    it('sensitive KDEs are stripped at enqueue while replay keeps the rest', async () => {
      const queue = await SyncQueue.load();
      await queue.enqueue(
        queued('k1', {
          inspection_date: '2026-12-05',
          quality_status: 'pass',
          inspector_name: 'Jane Auditor',
          supplier_name: 'Soma Farms',
          receiver_org: 'CannaChain',
          transferring_org: 'AgroSana',
          carrier: 'FastFreight',
          exporter_id: 'EXP-9',
        }),
      );

      const stored = (await queue.pending())[0].envelope;
      expect(new Set(Object.keys(stored['kdes'] as object))).toEqual(
        new Set(['inspection_date', 'quality_status']),
      );
      // Everything else replay needs survives the round-trip.
      expect(stored['cte_type']).toBe('quality_inspection');
      expect(stored['occurred_at']).toBe('2026-12-05T08:00:00Z');
      expect((stored['inputs'] as Record<string, unknown>[])[0]['lot_ref']).toBe('LOT-1');
      expect((stored['outputs'] as Record<string, unknown>[])[0]['lot_ref']).toBe('LOT-2');
    });

    it('sensitive KDE values never appear in the persisted bytes', async () => {
      const queue = await SyncQueue.load();
      await queue.enqueue(
        queued('k1', {
          inspection_date: '2026-12-05',
          inspector_name: 'Jane Auditor',
          supplier_name: 'Soma Farms',
          receiver_org: 'CannaChain',
          transferring_org: 'AgroSana',
          carrier: 'FastFreight',
          exporter_id: 'EXP-9',
        }),
      );

      const storage = new SyncStorage();
      const persisted = (await storage.readAllRaw()).join('\n');
      for (const secret of [
        'Jane Auditor',
        'Soma Farms',
        'CannaChain',
        'AgroSana',
        'FastFreight',
        'EXP-9',
      ]) {
        expect(persisted).not.toContain(secret);
      }
      expect(persisted).toContain('inspection_date'); // replay values kept
    });

    it('entries persisted before redaction are redacted when read', async () => {
      const storage = new SyncStorage();
      // Legacy v1 payload written before F-23 redaction existed.
      await storage.writeRaw(
        'soma_sync_queue_v1',
        '[{"idempotency_key":"k1","envelope":{"cte_type":"harvest",' +
          '"kdes":{"supplier_name":"Soma Farms","harvest_date":"2026-12-01"}},' +
          '"queued_at":"2026-12-05T08:00:00.000Z"}]',
      );
      const queue = new SyncQueue(storage);

      const pending = await queue.pending();
      expect(pending).toHaveLength(1);
      expect(pending[0].envelope['kdes']).toEqual({ harvest_date: '2026-12-01' });
    });
  });

  describe('F-23 — the persisted queue stays bounded', () => {
    it('the queue cap is enforced without evicting older entries', async () => {
      const queue = await SyncQueue.load();
      let accepted = 0;
      for (let i = 0; i < SyncQueue.maxQueueLength + 5; i++) {
        if (await queue.enqueue(queued(`k${i}`))) accepted++;
      }

      expect(accepted).toBe(SyncQueue.maxQueueLength);
      const pending = await queue.pending();
      expect(pending.length).toBe(SyncQueue.maxQueueLength);
      // FIFO and honest: the oldest entries are kept, the newest refused —
      // nothing is silently evicted to make room.
      expect(pending[0].idempotencyKey).toBe('k0');
      expect(pending[pending.length - 1].idempotencyKey).toBe(
        `k${SyncQueue.maxQueueLength - 1}`,
      );
    });
  });
});
