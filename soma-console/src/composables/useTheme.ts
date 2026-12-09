/**
 * Theme preference for the console (REQ-UI-05: dark / light / system).
 *
 * The soma-ui theme switches on the document root (`<html data-theme="…">`,
 * soma-ui README): `dark` (or absent) and `light`. `system` follows the OS
 * `prefers-color-scheme` live. The preference persists in localStorage — it is
 * a per-device UI concern, never server state. Dark is the default (design
 * record §2.1: dark editorial is the house theme; soma-ui ships dark when no
 * `data-theme` is set).
 */
import { computed, ref, watch } from "vue";
import type { STheme } from "soma-ui";

/** Explicit theme choice, or `system` to follow the OS setting. */
export type ThemePreference = STheme | "system";

const STORAGE_KEY = "soma-console.theme";
const LIGHT_QUERY = "(prefers-color-scheme: light)";

function readPreference(): ThemePreference {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (raw === "dark" || raw === "light" || raw === "system") return raw;
  } catch {
    // Storage unavailable (e.g. private mode) — the brand default applies.
  }
  return "dark";
}

/** The stored preference (`dark` | `light` | `system`) — read-only from UI code. */
export const preference = ref<ThemePreference>(readPreference());
const query = window.matchMedia(LIGHT_QUERY);
const systemLight = ref(query.matches);

/** The theme actually on screen right now. */
export const resolvedTheme = computed<STheme>(() =>
  preference.value === "system" ? (systemLight.value ? "light" : "dark") : preference.value,
);

/** Apply the resolved theme to the document root (soma-ui theme contract). */
export function applyTheme(): void {
  document.documentElement.dataset.theme = resolvedTheme.value;
}

/** Persist + apply a new preference (`dark` | `light` | `system`). */
export function setThemePreference(next: ThemePreference): void {
  preference.value = next;
  try {
    window.localStorage.setItem(STORAGE_KEY, next);
  } catch {
    // Storage unavailable — the choice still applies to this session.
  }
  applyTheme();
}

query.addEventListener("change", () => {
  systemLight.value = query.matches;
  if (preference.value === "system") applyTheme();
});

watch(resolvedTheme, applyTheme);
