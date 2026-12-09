/**
 * Server contracts for the SomaNetworkCore console (SFT-38 §1).
 *
 * These shapes mirror the Inertia props serialized by
 * apps/networkcore/inertia.py (shared props) and apps/networkcore/console_ui.py
 * (page props). Keep the two sides in lockstep — tests/test_inertia.py pins the
 * Python side.
 */

/** UI locales shipped from day one (SFT-38 §3). */
export type AppLocale = "en" | "es";

export interface SharedTenant {
  id: string;
  name: string;
  slug: string;
}

export interface SharedUser {
  id: string;
  username: string;
  displayName: string;
  email: string;
  role: string;
  isSuperuser: boolean;
  language: string;
  tenant: SharedTenant | null;
}

/** Shared props on every Inertia page. */
export interface SharedProps {
  user: SharedUser | null;
  locale: AppLocale;
}

/** A provisioning gap reported for a company (overview page). */
export type PendingMissing = "organization" | "owner" | "modules";

export interface PendingCompany {
  id: string;
  name: string;
  missing: PendingMissing[];
}

/* Row shapes are type aliases (not interfaces) on purpose: soma-ui's STable
 * rows are `Record<string, unknown>`, and object type aliases carry an implicit
 * index signature that interfaces lack. */
export type ModuleUsage = {
  key: string;
  product: string;
  count: number;
};

/** Props of the CoreOverview page (console_ui._overview_props). */
export interface OverviewProps {
  companies: { total: number; active: number };
  moduleAssignments: { active: number; suspended: number };
  moduleUsage: ModuleUsage[];
  pendingProvisioning: { count: number; companies: PendingCompany[] };
}

export type CompanyRow = {
  id: string;
  name: string;
  slug: string;
  ruc: string;
  organizations: number;
  modules: string[];
  users: number;
  active: boolean;
  createdAt: string;
};

export interface CompanyTotals {
  companies: number;
  active: number;
  organizations: number;
  users: number;
  moduleAssignments: number;
}

/** Props of the CoreCompanies page (console_ui._companies_props). */
export interface CompaniesProps {
  totals: CompanyTotals;
  companies: CompanyRow[];
}

/** Sidebar sections of the app shell (SFT-38 §1). */
export type AppSection = "overview" | "companies" | "wizard" | "settings" | "none";

/** A localized problem: catalog key + interpolation params (never raw text). */
export interface LocalizedError {
  key: string;
  params?: Record<string, string | number>;
}

/* --- company provisioning wizard (apps/networkcore/wizard_ui.py) ----------- */

/** One SRI-aligned industry vertical (apps/directory/verticals.VERTICALS). */
export interface WizardVertical {
  key: string;
  name: string;
  code: string;
}

export interface WizardCrop {
  key: string;
  name: string;
}

export interface WizardSegment {
  key: string;
  thcDefault: string;
}

/** One cannabis capability gate (apps/directory/capability.license_requirements). */
export interface WizardCapability {
  operation: string;
  required: string[];
}

/** One AM 003-2025 license type + its typed fields (wizard_ui._options). */
export interface LicenseOption {
  code: string;
  regulationNumber: number;
  name: string;
  conditions: string;
  number: string;
  issuer: string;
  issuedOn: string;
  expiresOn: string;
}

export interface WizardOptions {
  verticals: WizardVertical[];
  crops: WizardCrop[];
  segments: WizardSegment[];
  licenses: LicenseOption[];
  features: string[];
  capabilities: WizardCapability[];
}

/** Typed per-license fields — mirror apps.farm.wizard.empty_state()["licenses"]. */
export interface WizardLicenseFields {
  number: string;
  issuer: string;
  issued_on: string;
  expires_on: string;
}

/**
 * Wizard state — exactly the domain state shape of apps.farm.wizard (snake
 * case, server lockstep; tests/test_inertia.py pins the Python side). The
 * verified fields (sri_status / taxpayer_type) are server-written only.
 */
export interface WizardState {
  ruc: string;
  legal_name: string;
  erp_ref: string;
  industry: string;
  secondary_verticals: string[];
  sri_status: string;
  taxpayer_type: string;
  crops: string[];
  segments: string[];
  licenses: Record<string, WizardLicenseFields>;
  thc: Record<string, string>;
  features: Record<string, boolean>;
  owner_username: string;
  owner_email: string;
  org_id: string;
}

/** Live-verified SRI fact (labels localized from `key` in the catalog). */
export interface SriFact {
  key: string;
  value: string;
}

export interface SriLookupResponse {
  ok: boolean;
  status: "ok" | "invalid" | "unavailable";
  detail: string;
  facts: SriFact[];
  state: WizardState;
}

export interface ProvisionInvite {
  mode: string;
  detail: string;
  to: string;
  error: string;
}

export interface ProvisionReport {
  created: boolean;
  legalName: string;
  ruc: string;
  tenant: { name: string; slug: string };
  changes: string[];
  owner: string;
  invite: ProvisionInvite | null;
}

export interface WizardSaveResponse {
  ok: boolean;
  report?: ProvisionReport;
  state?: WizardState;
  errors?: { message: string }[];
}

/** Props of the CoreWizard page (wizard_ui.core_wizard). */
export interface CoreWizardProps {
  state: WizardState;
  orgId: string;
  options: WizardOptions;
}

/* --- settings area (apps/networkcore/settings_ui.py, REQ-UI-05) ------------ */

/** The acting user's own profile row (username is identity — read-only). */
export interface SettingsProfile {
  username: string;
  displayName: string;
  email: string;
  role: string;
  isSuperuser: boolean;
}

/** Tenant (company) of the acting user — shown read-only in Settings. */
export interface SettingsTenant {
  id: string;
  name: string;
  slug: string;
  active: boolean;
}

/** One organization of the tenant (apps/directory/models.Organization). */
export interface SettingsOrganization {
  id: string;
  name: string;
  ruc: string;
}

/** Props of the Settings page (settings_ui.console_settings). */
export interface SettingsProps {
  profile: SettingsProfile;
  tenant: SettingsTenant | null;
  organizations: SettingsOrganization[];
}

/** Shape of every settings write response (profile / password). */
export interface SettingsWriteResponse {
  ok: boolean;
  errors?: LocalizedError[];
}
