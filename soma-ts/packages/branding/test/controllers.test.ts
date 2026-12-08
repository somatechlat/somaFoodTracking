// SPDX-License-Identifier: Apache-2.0
/// Branding/theme controllers — startup fallback, tenant switch, theme cycle.
import { describe, expect, it } from 'vitest';

import { BrandingConfig } from '../src/branding_models';
import { BrandingController, type BrandingApi } from '../src/branding_controller';
import { ThemeModeController, type StringStore } from '../src/theme_controller';

function fixtureStore(): StringStore & { data: Map<string, string> } {
  const data = new Map<string, string>();
  return {
    data,
    getItem: (key) => data.get(key) ?? null,
    setItem: (key, value) => void data.set(key, value),
  };
}

describe('theme mode controller', () => {
  it('defaults to dark-first and persists the cycle order', async () => {
    const store = fixtureStore();
    const controller = new ThemeModeController(store);
    expect(controller.mode).toBe('dark');

    await controller.cycle();
    expect(controller.mode).toBe('light');
    await controller.cycle();
    expect(controller.mode).toBe('system');
    await controller.cycle();
    expect(controller.mode).toBe('dark');
    expect(store.data.get('soma_theme_mode')).toBe('dark');
  });

  it('restores the persisted mode on load', async () => {
    const store = fixtureStore();
    store.data.set('soma_theme_mode', 'light');
    const controller = new ThemeModeController(store);
    await controller.load();
    expect(controller.mode).toBe('light');
  });
});

describe('branding controller', () => {
  const serverBranding = BrandingConfig.fromJson({ app_name: 'Tenant One', tenant: 't1' });

  function apiFor(behavior: (tenant: string) => Promise<BrandingConfig>): {
    api: (tenant: string) => BrandingApi;
    seen: string[];
  } {
    const seen: string[] = [];
    return {
      seen,
      api: (clientTenant: string) => ({
        getBranding: (tenant: string) => {
          seen.push(`${clientTenant}:${tenant}`);
          return behavior(tenant);
        },
      }),
    };
  }

  it('falls back to neutral branding when the API is unreachable', async () => {
    const { api, seen } = apiFor(() => Promise.reject(new Error('offline')));
    const controller = new BrandingController(api, 't1');
    await controller.load();
    expect(seen).toEqual(['t1:t1']);
    const state = controller.state;
    expect(state.status).toBe('ready');
    if (state.status === 'ready') {
      expect(state.branding.appName).toBe('SomaFoodTracking'); // defaults
    }
  });

  it('a tenant switch rebuilds the client (X-Tenant follows the tenant)', async () => {
    const { api, seen } = apiFor((tenant) =>
      Promise.resolve(
        tenant === 't2'
          ? serverBranding
          : BrandingConfig.defaults(),
      ),
    );
    const controller = new BrandingController(api, 't1');
    await controller.reload('t2');
    expect(seen).toEqual(['t2:t2']);
    const state = controller.state;
    if (state.status === 'ready') {
      expect(state.branding.appName).toBe('Tenant One');
    }
    expect(controller.tenant).toBe('t2');
  });
});
