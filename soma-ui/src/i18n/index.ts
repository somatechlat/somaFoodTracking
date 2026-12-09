import { createI18n } from 'vue-i18n'
import { inject, type InjectionKey } from 'vue'
import en from './en.json'
import es from './es.json'

/** Locales shipped with soma-ui components. */
export type SomaUiLocale = 'en' | 'es'

/** A locale catalog: nested maps of message keys to strings. */
export interface SomaUiMessageCatalog {
  [key: string]: string | SomaUiMessageCatalog
}

/**
 * The minimal i18n surface soma-ui components need. Any vue-i18n `Composer`
 * (or `I18n.global`) satisfies this structurally, so hosts keep full control
 * of their own instance and catalogs.
 */
export interface SomaUiI18n {
  /**
   * Translates `key`, interpolating `{named}` placeholders from `params`.
   * Kept structurally compatible with vue-i18n's `ComposerTranslation`.
   */
  t(key: string, params?: Record<string, string | number>): string
  locale: { value: string }
}

/**
 * Component string catalogs. Host applications that keep their own vue-i18n
 * instance can merge these into their catalogs (see `withSomaUiMessages`) and
 * pass the instance to the SomaUi plugin.
 */
export const somaUiMessages: Record<SomaUiLocale, SomaUiMessageCatalog> = {
  en: { ...en },
  es: { ...es },
}

/** Provide/inject key through which components receive their i18n composer. */
export const somaUiI18nKey: InjectionKey<SomaUiI18n> = Symbol('soma-ui-i18n')

export interface CreateSomaUiI18nOptions {
  /** Initial locale. Defaults to English. */
  locale?: SomaUiLocale
  /** Fallback locale for missing keys. Defaults to English. */
  fallbackLocale?: SomaUiLocale
  /** Extra messages merged on top of the shipped catalogs. */
  messages?: Partial<Record<SomaUiLocale, SomaUiMessageCatalog>>
}

/**
 * Creates a standalone vue-i18n composer preloaded with the soma-ui
 * component strings. Use it when the host app does not manage i18n itself.
 */
export function createSomaUiI18n(options: CreateSomaUiI18nOptions = {}): SomaUiI18n {
  const i18n = createI18n({
    legacy: false,
    locale: options.locale ?? 'en',
    fallbackLocale: options.fallbackLocale ?? 'en',
    missingWarn: false,
    fallbackWarn: false,
    messages: {
      en: { ...somaUiMessages.en, ...options.messages?.en },
      es: { ...somaUiMessages.es, ...options.messages?.es },
    },
  })
  return i18n.global
}

/**
 * Merges the soma-ui component strings into a host application's catalogs,
 * so a single vue-i18n instance can drive both app and component strings.
 * Host keys win over component keys of the same name.
 */
export function withSomaUiMessages(
  messages: Partial<Record<SomaUiLocale, SomaUiMessageCatalog>>,
): Record<SomaUiLocale, SomaUiMessageCatalog> {
  return {
    en: { ...somaUiMessages.en, ...messages.en },
    es: { ...somaUiMessages.es, ...messages.es },
  }
}

/**
 * Default instance used when no composer is provided. Keeps components
 * functional standalone (and in tests) with English strings.
 */
export const defaultSomaUiI18n: SomaUiI18n = createSomaUiI18n()

/**
 * Returns the i18n composer for soma-ui components. Resolution order:
 * the composer provided via the SomaUi plugin (or an explicit
 * `provide(somaUiI18nKey, …)`), then the built-in default instance.
 */
export function useSomaI18n(): SomaUiI18n {
  return inject(somaUiI18nKey, defaultSomaUiI18n)
}
