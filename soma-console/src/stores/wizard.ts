/**
 * Company provisioning wizard store (SFT-38 flagship screen).
 *
 * Client-side step state for the multi-step wizard (back/next with state
 * preserved). Validation mirrors the domain rules structurally (the server
 * re-validates through apps.farm.wizard.build_spec before anything is
 * provisioned); all error text is catalog-keyed — never raw strings.
 *
 * The VERIFIED SRI fields (sri_status / taxpayer_type) are written by the
 * server only (wizard_ui._verify_sri): the store never sets them.
 */
import { defineStore } from "pinia";
import { postJson } from "../api";
import { validateStep, type WizardError } from "../pages/wizard/validation";
import type {
  CoreWizardProps,
  ProvisionReport,
  SriFact,
  SriLookupResponse,
  WizardOptions,
  WizardSaveResponse,
  WizardState,
} from "../types";

export type { WizardError } from "../pages/wizard/validation";

export type WizardStepKey =
  | "company"
  | "industry"
  | "verticals"
  | "modules"
  | "users"
  | "review";

export const WIZARD_STEPS: readonly WizardStepKey[] = [
  "company",
  "industry",
  "verticals",
  "modules",
  "users",
  "review",
];

export type WizardListField = "crops" | "segments" | "secondary_verticals";

function emptyLicenseFields(): { number: string; issuer: string; issued_on: string; expires_on: string } {
  return { number: "", issuer: "", issued_on: "", expires_on: "" };
}

export function emptyWizardState(): WizardState {
  return {
    ruc: "",
    legal_name: "",
    erp_ref: "",
    industry: "agriculture",
    secondary_verticals: [],
    sri_status: "",
    taxpayer_type: "",
    crops: [],
    segments: [],
    licenses: {},
    thc: {},
    features: {},
    owner_username: "",
    owner_email: "",
    org_id: "",
  };
}

function emptyWizardOptions(): WizardOptions {
  return {
    verticals: [],
    crops: [],
    segments: [],
    licenses: [],
    features: [],
    capabilities: [],
  };
}

export const useWizardStore = defineStore("wizard", {
  state: () => ({
    step: 1,
    stepAttempted: false,
    draft: emptyWizardState(),
    options: emptyWizardOptions(),
    lookupBusy: false,
    lookupStatus: "idle" as "idle" | "ok" | "invalid" | "unavailable",
    lookupFacts: [] as SriFact[],
    lookupDetail: "",
    saving: false,
    saveErrors: [] as WizardError[],
    report: null as ProvisionReport | null,
  }),
  getters: {
    stepKey: (state): WizardStepKey => WIZARD_STEPS[state.step - 1] ?? "company",
    stepErrors: (state): WizardError[] =>
      validateStep(state.step, WIZARD_STEPS[state.step - 1] ?? "company", state.draft),
    /** Errors surface after a real attempt (next/save) — never preemptively. */
    visibleErrors: (state): WizardError[] =>
      state.stepAttempted
        ? validateStep(state.step, WIZARD_STEPS[state.step - 1] ?? "company", state.draft)
        : [],
    isLastStep: (state): boolean => state.step === WIZARD_STEPS.length,
  },
  actions: {
    /** Seed the store from the server props (blank or reopened company). */
    init(props: CoreWizardProps): void {
      this.draft = props.state;
      this.options = props.options;
      this.step = 1;
      this.stepAttempted = false;
      this.lookupStatus = "idle";
      this.lookupFacts = [];
      this.lookupDetail = "";
      this.saveErrors = [];
      this.report = null;
    },

    next(): void {
      if (this.stepErrors.length === 0 && this.step < WIZARD_STEPS.length) {
        this.step += 1;
        this.stepAttempted = false;
      } else {
        this.stepAttempted = true;
      }
    },

    back(): void {
      if (this.step > 1) {
        this.step -= 1;
        this.stepAttempted = false;
      }
    },

    goTo(step: number): void {
      if (step >= 1 && step <= WIZARD_STEPS.length) {
        this.step = step;
        this.stepAttempted = false;
      }
    },

    toggleListField(field: WizardListField, value: string): void {
      const list = this.draft[field];
      const index = list.indexOf(value);
      if (index >= 0) list.splice(index, 1);
      else list.push(value);
    },

    /** Replace a multi-select list wholesale (SFilterChips emits the array). */
    setListField(field: WizardListField, values: string[]): void {
      this.draft[field] = [...values];
    },

    setFeature(key: string, on: boolean): void {
      this.draft.features[key] = on;
    },

    setLicenseField(code: string, field: keyof WizardState["licenses"][string], value: string): void {
      const row = this.draft.licenses[code] ?? emptyLicenseFields();
      this.draft.licenses[code] = { ...row, [field]: value.trim() };
    },

    setThc(segment: string, value: string): void {
      this.draft.thc[segment] = value.trim();
    },

    /** Live SRI lookup through the domain service (honest degradation). */
    async lookup(): Promise<void> {
      this.lookupBusy = true;
      try {
        const response = await postJson<SriLookupResponse>("/core/wizard/lookup", {
          state: this.draft,
        });
        this.lookupStatus = response.status;
        this.lookupFacts = response.facts;
        this.lookupDetail = response.detail;
        if (response.status === "ok") {
          // Server-verified fields flow back in `state` (never client-written).
          this.draft = response.state;
        }
      } catch {
        this.lookupStatus = "unavailable";
        this.lookupFacts = [];
        this.lookupDetail = "";
      } finally {
        this.lookupBusy = false;
      }
    },

    /** Save through the domain service (apps.core.provisioning.provision_company). */
    async save(): Promise<boolean> {
      this.saving = true;
      this.saveErrors = [];
      try {
        const response = await postJson<WizardSaveResponse>("/core/wizard/save", {
          state: this.draft,
        });
        if (response.ok && response.report) {
          this.report = response.report;
          if (response.state) this.draft = response.state;
          return true;
        }
        this.saveErrors = [
          {
            key: "wizard.errors.domain",
            params: { detail: (response.errors ?? []).map((e) => e.message).join("; ") },
          },
        ];
        return false;
      } catch {
        this.saveErrors = [{ key: "wizard.errors.transport" }];
        return false;
      } finally {
        this.saving = false;
      }
    },

    /** Start another company from the review report. */
    startOver(): void {
      this.draft = emptyWizardState();
      this.step = 1;
      this.stepAttempted = false;
      this.lookupStatus = "idle";
      this.lookupFacts = [];
      this.lookupDetail = "";
      this.saveErrors = [];
      this.report = null;
    },
  },
});
