// SPDX-License-Identifier: Apache-2.0
/// Branding controller — loads personalization-as-data at startup.
///
/// Falls back to neutral branding when the API is unreachable (degradation
/// rule, SFT-04 §9): personalization is never a hard dependency.
import { BrandingConfig } from './branding_models';

/// The slice of the API client this controller needs. The concrete
/// `ApiClient` satisfies it structurally — the branding layer never depends on
/// the transport layer.
export interface BrandingApi {
  getBranding(tenant: string): Promise<BrandingConfig>;
}

export type BrandingState =
  | { readonly status: 'loading' }
  | { readonly status: 'ready'; readonly branding: BrandingConfig }
  | { readonly status: 'error'; readonly error: unknown };

type Listener = () => void;

export class BrandingController {
  private current: BrandingState = { status: 'loading' };
  private readonly listeners = new Set<Listener>();
  private currentTenant: string;

  /// `apiFor` is called per tenant so a tenant switch (QR deep link) rebuilds
  /// the API client and `X-Tenant` follows the active tenant.
  constructor(
    private readonly apiFor: (tenant: string) => BrandingApi,
    tenant: string,
  ) {
    this.currentTenant = tenant;
  }

  get state(): BrandingState {
    return this.current;
  }

  get tenant(): string {
    return this.currentTenant;
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  async load(): Promise<void> {
    try {
      const branding = await this.apiFor(this.currentTenant).getBranding(this.currentTenant);
      this.set({ status: 'ready', branding });
    } catch {
      // Degradation: neutral branding, app remains usable offline.
      this.set({ status: 'ready', branding: BrandingConfig.defaults() });
    }
  }

  /// Force a refresh (e.g. tenant switch from a QR deep link).
  async reload(tenant: string): Promise<void> {
    this.currentTenant = tenant;
    this.set({ status: 'loading' });
    try {
      const branding = await this.apiFor(tenant).getBranding(tenant);
      this.set({ status: 'ready', branding });
    } catch (error) {
      this.set({ status: 'error', error });
    }
  }

  private set(state: BrandingState): void {
    this.current = state;
    for (const listener of [...this.listeners]) listener();
  }
}
