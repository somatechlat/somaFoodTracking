// SPDX-License-Identifier: Apache-2.0
/// App services — the composition root mirroring the Dart Riverpod providers:
/// one API client per tenant, branding controller, theme mode, sync controller.
import { ApiClient } from '@soma/api-client';
import { BrandingController, ThemeModeController } from '@soma/branding';
import { SyncQueue } from '@soma/sync';

import { apiBase, initialTenant } from '../config';
import { SyncController } from './sync_controller';

export class AppServices {
  readonly branding: BrandingController;
  readonly themeMode: ThemeModeController;
  readonly sync: SyncController;
  private readonly clients = new Map<string, ApiClient>();

  constructor() {
    this.branding = new BrandingController((tenant) => this.clientFor(tenant), initialTenant);
    this.themeMode = new ThemeModeController();
    this.sync = new SyncController(
      () => SyncQueue.load(),
      () => this.clientFor(this.branding.tenant),
    );
  }

  /// One client per tenant so `X-Tenant` follows the active tenant (F-15).
  clientFor(tenant: string): ApiClient {
    let client = this.clients.get(tenant);
    if (!client) {
      client = new ApiClient({ baseUrl: apiBase, tenantSlug: tenant });
      this.clients.set(tenant, client);
    }
    return client;
  }

  get api(): ApiClient {
    return this.clientFor(this.branding.tenant);
  }
}
