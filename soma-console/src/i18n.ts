import { createI18n } from "vue-i18n";
import { somaUiMessages } from "soma-ui";
import type { AppLocale } from "./types";

/**
 * vue-i18n for the console (SFT-38 §3). Catalogs are lazy locale chunks (each
 * locale loads on first use); the soma-ui component strings merge into the
 * same catalogs so one composer drives every visible string.
 */
export const APP_LOCALES: readonly AppLocale[] = ["en", "es"];

export const i18n = createI18n({
  legacy: false,
  locale: "es", // SFT-38 §2.3: default Español (Latinoamérica); English secondary
  fallbackLocale: "en",
  missingWarn: false,
  fallbackWarn: false,
});

type Catalog = Record<string, unknown>;

const appCatalogs: Record<AppLocale, () => Promise<{ default: Catalog }>> = {
  en: () => import("./i18n/en.json"),
  es: () => import("./i18n/es.json"),
};

/** Load (once) and activate a locale. */
export async function installLocale(locale: AppLocale): Promise<void> {
  // The active locale of createI18n counts as "available" even before its
  // catalog is loaded — so check for real messages, not availability.
  if (Object.keys(i18n.global.getLocaleMessage(locale)).length === 0) {
    const catalog = await appCatalogs[locale]();
    i18n.global.setLocaleMessage(locale, {
      ...somaUiMessages[locale],
      ...catalog.default,
    });
  }
  applyLocale(locale);
}

/** Activate an already-installed locale (instant switcher feedback). */
export function applyLocale(locale: AppLocale): void {
  i18n.global.locale.value = locale;
  document.documentElement.lang = locale;
}

/** Guard for the `switch (x: AppLocale)` call sites. */
export function isAppLocale(value: unknown): value is AppLocale {
  return value === "en" || value === "es";
}
