/**
 * Wizard validation (SFT-38 flagship screen): pure structural checks per
 * step. The server re-validates everything through
 * apps.farm.wizard.build_spec before provisioning — this module only gives
 * the operator real, early feedback. Errors are catalog keys + params, never
 * raw strings (REQ-I18N-01).
 */
import type { LocalizedError, WizardState } from "../../types";

/** A localized validation problem: catalog key + interpolation params. */
export type WizardError = LocalizedError;

const RUC_PATTERN = /^\d{13}$/; // structural RUC rule (apps/directory/sri)
const ISO_DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const NUMBER_PATTERN = /^\d+(\.\d+)?$/;

/** Per-step structural validation (the server re-validates before provisioning). */
export function validateStep(step: number, stepKey: string, state: WizardState): WizardError[] {
  const errors: WizardError[] = [];
  if (stepKey === "company") {
    const ruc = state.ruc.trim();
    if (!ruc) errors.push({ key: "wizard.errors.rucRequired" });
    else if (!RUC_PATTERN.test(ruc)) errors.push({ key: "wizard.errors.rucFormat" });
    if (!state.legal_name.trim()) errors.push({ key: "wizard.errors.legalNameRequired" });
  }
  if (stepKey === "industry") {
    if (!state.industry.trim()) errors.push({ key: "wizard.errors.industryRequired" });
  }
  if (stepKey === "verticals") {
    if (state.crops.includes("cannabis") && state.segments.length === 0) {
      errors.push({ key: "wizard.errors.cannabisSegment" });
    }
    for (const [segment, value] of Object.entries(state.thc)) {
      const raw = (value ?? "").trim();
      if (raw && !NUMBER_PATTERN.test(raw)) {
        errors.push({ key: "wizard.errors.thcNumeric", params: { segment } });
      }
    }
    for (const [code, row] of Object.entries(state.licenses)) {
      const typed = [row.issuer, row.issued_on, row.expires_on].some((field) => field.trim());
      if (typed && !row.number.trim()) {
        errors.push({ key: "wizard.errors.licenseNumberRequired", params: { code } });
      }
      for (const field of [row.issued_on, row.expires_on]) {
        if (field.trim() && !ISO_DATE_PATTERN.test(field.trim())) {
          errors.push({ key: "wizard.errors.dateIso", params: { code } });
        }
      }
    }
  }
  if (stepKey === "users") {
    const username = state.owner_username.trim();
    const email = state.owner_email.trim();
    if (email && !username) errors.push({ key: "wizard.errors.ownerUsernameRequired" });
    if (username && !email) errors.push({ key: "wizard.errors.ownerEmailRequired" });
    if (email && !EMAIL_PATTERN.test(email)) errors.push({ key: "wizard.errors.ownerEmailInvalid" });
  }
  return errors;
}
