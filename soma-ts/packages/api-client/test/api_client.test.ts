// SPDX-License-Identifier: Apache-2.0
/// Tenant header propagation (F-15): every request carries `X-Tenant` when a
/// tenant slug is configured, and omits it when not — the same optional-header
/// pattern as the bearer token.
import { beforeEach, describe, expect, it } from 'vitest';

import { ApiClient, ApiException } from '../src/api_client';

describe('api client', () => {
  let seen: Request[];

  beforeEach(() => {
    seen = [];
  });

  function recording(opts: { status?: number; body?: string } = {}): typeof fetch {
    const { status = 200, body = '{"event_types": []}' } = opts;
    return async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      seen.push(new Request(input, init));
      return new Response(body, { status });
    };
  }

  function client(opts: {
    tenantSlug?: string;
    bearerToken?: string;
    fetch?: typeof fetch;
  } = {}): ApiClient {
    return new ApiClient({
      baseUrl: 'https://api.test/api/v1',
      tenantSlug: opts.tenantSlug,
      bearerToken: opts.bearerToken,
      fetch: opts.fetch ?? recording(),
    });
  }

  it('X-Tenant is sent on GET requests when a tenant slug is configured', async () => {
    await client({ tenantSlug: 'soma-farms' }).getEventTypes();
    expect(seen[0].headers.get(ApiClient.tenantHeader)).toBe('soma-farms');
    expect(new URL(seen[0].url).pathname).toBe('/api/v1/config/event-types');
  });

  it('X-Tenant is sent on POST /events together with Idempotency-Key', async () => {
    await client({
      tenantSlug: 'soma-farms',
      fetch: recording({ body: '{"event_id": "e1", "status": "accepted"}' }),
    }).postEvent({ cte_type: 'planting' }, { idempotencyKey: 'k1' });
    expect(seen[0].headers.get(ApiClient.tenantHeader)).toBe('soma-farms');
    expect(seen[0].headers.get('idempotency-key')).toBe('k1');
  });

  it('X-Tenant is absent when no tenant slug is configured', async () => {
    await client().getEventTypes();
    expect(seen[0].headers.has(ApiClient.tenantHeader)).toBe(false);
  });

  it('X-Tenant is absent when the tenant slug is empty', async () => {
    await client({ tenantSlug: '' }).getEventTypes();
    expect(seen[0].headers.has(ApiClient.tenantHeader)).toBe(false);
  });

  it('bearer token and tenant slug are independent optional headers', async () => {
    await client({ bearerToken: 'tok-1' }).getEventTypes();
    expect(seen[0].headers.get('authorization')).toBe('Bearer tok-1');
    expect(seen[0].headers.has(ApiClient.tenantHeader)).toBe(false);
  });

  it('HTTP error responses surface as ApiException with status and problem detail', async () => {
    const api = client({
      fetch: recording({
        status: 400,
        body: '{"title": "Bad Request", "detail": "tenant-required"}',
      }),
    });
    let caught: unknown = null;
    try {
      await api.getEventTypes();
    } catch (e) {
      caught = e;
    }
    expect(caught).toBeInstanceOf(ApiException);
    const e = caught as ApiException;
    expect(e.statusCode).toBe(400);
    expect(e.title).toBe('Bad Request');
    expect(e.detail).toBe('tenant-required');
  });
});
