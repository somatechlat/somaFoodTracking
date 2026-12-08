// SPDX-License-Identifier: Apache-2.0
/// SomaCommon API client (SFT-07) — the one contract every platform speaks.
///
/// Never talks to Odoo or the ledger directly (ADR-SFT-003 boundary): all
/// backend access goes through SomaCommon API.
import { BrandingConfig } from '@soma/branding';

import {
  EventAccepted,
  EventStatus,
  EventTypeProfile,
  LotJourney,
  asList,
  asMap,
  asOptionalString,
  type JsonMap,
} from './models';

export class ApiException extends Error {
  readonly statusCode: number;
  readonly title: string;
  readonly detail: string;

  constructor(statusCode: number, title: string, detail = '') {
    super(`ApiException(${statusCode}: ${title} ${detail})`);
    this.name = 'ApiException';
    this.statusCode = statusCode;
    this.title = title;
    this.detail = detail;
  }
}

export interface ApiClientOptions {
  /// Base URL of SomaCommon API, e.g. `https://api.somafoodtracking.pro/api/v1`.
  baseUrl: string;
  bearerToken?: string;

  /// Tenant slug sent as [tenantHeader] on every request when set (F-15).
  /// Resolved from the app's tenant config and updated on a tenant switch (QR
  /// deep link), mirroring how [bearerToken] is applied.
  tenantSlug?: string;

  /// Injectable transport (the same seam as `http.Client` on Dart).
  fetch?: typeof fetch;
}

export class ApiClient {
  readonly baseUrl: string;
  readonly bearerToken: string | undefined;
  readonly tenantSlug: string | undefined;
  private readonly transport: typeof fetch;

  constructor(options: ApiClientOptions) {
    this.baseUrl = options.baseUrl;
    this.bearerToken = options.bearerToken;
    this.tenantSlug = options.tenantSlug;
    this.transport = options.fetch ?? globalThis.fetch.bind(globalThis);
  }

  /// Multi-tenant routing header understood by SomaCommon API
  /// (`X-Tenant: <slug>`, e.g. `soma-farms`).
  static readonly tenantHeader = 'X-Tenant';

  static newCorrelationId(): string {
    const bytes = new Uint8Array(16);
    globalThis.crypto.getRandomValues(bytes);
    return [...bytes].map((b) => b.toString(16).padStart(2, '0')).join('');
  }

  static newIdempotencyKey(): string {
    return ApiClient.newCorrelationId();
  }

  private get headers(): Record<string, string> {
    return {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      'X-Correlation-ID': ApiClient.newCorrelationId(),
      ...(this.bearerToken !== undefined ? { Authorization: `Bearer ${this.bearerToken}` } : {}),
      ...(this.tenantSlug !== undefined && this.tenantSlug !== ''
        ? { [ApiClient.tenantHeader]: this.tenantSlug }
        : {}),
    };
  }

  private uri(path: string, query?: Record<string, string>): URL {
    const url = new URL(`${this.baseUrl}/${path}`);
    if (query) {
      for (const [key, value] of Object.entries(query)) url.searchParams.set(key, value);
    }
    return url;
  }

  private async getJson(path: string, query?: Record<string, string>): Promise<JsonMap> {
    const res = await this.transport(this.uri(path, query).toString(), {
      method: 'GET',
      headers: this.headers,
    });
    return this.decode(res);
  }

  private async decode(res: Response): Promise<JsonMap> {
    if (res.status >= 200 && res.status < 300) {
      const body = await res.text();
      return body === '' ? {} : asMap(JSON.parse(body));
    }
    let title = `HTTP ${res.status}`;
    let detail = '';
    try {
      const problem = asMap(JSON.parse(await res.text()));
      title = asOptionalString(problem['title']) ?? title;
      detail = asOptionalString(problem['detail']) ?? '';
    } catch {
      /* non-problem body */
    }
    throw new ApiException(res.status, title, detail);
  }

  // --- Personalization (ADR-SFT-005) -----------------------------------------

  async getBranding(tenant: string): Promise<BrandingConfig> {
    const json = await this.getJson('config/branding', { tenant });
    return BrandingConfig.fromJson(json);
  }

  // --- Configuration API (SFT-07 §3) ----------------------------------------

  async getEventTypes(): Promise<EventTypeProfile[]> {
    const json = await this.getJson('config/event-types');
    return asList(json['event_types']).map((e) => EventTypeProfile.fromJson(asMap(e)));
  }

  // --- Event Collection API (SFT-07 §3) -------------------------------------

  /// Post one CTE event. `idempotencyKey` makes retries safe (SFT-07 §2).
  async postEvent(
    envelope: JsonMap,
    options: { idempotencyKey: string },
  ): Promise<EventAccepted> {
    const res = await this.transport(this.uri('events').toString(), {
      method: 'POST',
      headers: { ...this.headers, 'Idempotency-Key': options.idempotencyKey },
      body: JSON.stringify(envelope),
    });
    const json = await this.decode(res);
    return EventAccepted.fromJson(json);
  }

  async getEventStatus(eventId: string): Promise<EventStatus> {
    const json = await this.getJson(`events/${eventId}/status`);
    return EventStatus.fromJson(json);
  }

  // --- Lots & Genealogy (SFT-07 §3) -----------------------------------------

  async getLotJourney(lotRef: string): Promise<LotJourney> {
    const json = await this.getJson(`lots/${lotRef}/journey`);
    return LotJourney.fromJson(json);
  }
}
