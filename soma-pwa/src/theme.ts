/**
 * Theme application for the field PWA (SFT-38 §2): the soma-ui theme switches
 * on the document root (`<html data-theme="…">`, soma-ui README) — `dark` (or
 * absent) and `light`. The preference persists in localStorage (per-device UI
 * concern, never server state) and dark is the default (design record §2.1).
 */
import { computed, ref } from "vue";
import type { STheme } from "soma-ui";

const STORAGE_KEY = "soma-pwa.theme";

function readTheme(): STheme {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (raw === "light" || raw === "dark") return raw;
  } catch {
    // Storage unavailable (e.g. private mode) — the brand default applies.
  }
  return "dark";
}

/** The theme on screen (`dark` | `light`). */
export const theme = ref<STheme>(readTheme());

/** Apply the current theme to the document root (soma-ui theme contract). */
export function applyTheme(): void {
  document.documentElement.dataset.theme = theme.value;
}

/** Persist + apply a new theme. */
export function setTheme(next: STheme): void {
  theme.value = next;
  try {
    window.localStorage.setItem(STORAGE_KEY, next);
  } catch {
    // Storage unavailable — the choice still applies to this session.
  }
  applyTheme();
}

/** Current theme as `STheme` (for controlled soma-ui inputs). */
export const currentTheme = computed<STheme>(() => theme.value);