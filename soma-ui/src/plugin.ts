import type { App, Component, Plugin } from 'vue'
import {
  createSomaUiI18n,
  somaUiI18nKey,
  type SomaUiI18n,
  type SomaUiLocale,
} from './i18n'
import { createToastStore, toastKey } from './components/toast'
import SBadge from './components/SBadge.vue'
import SButton from './components/SButton.vue'
import SCard from './components/SCard.vue'
import SCheckbox from './components/SCheckbox.vue'
import SCombobox from './components/SCombobox.vue'
import SDialog from './components/SDialog.vue'
import SField from './components/SField.vue'
import SFilterChips from './components/SFilterChips.vue'
import SGauge from './components/SGauge.vue'
import SHeatStrip from './components/SHeatStrip.vue'
import SHistogram from './components/SHistogram.vue'
import SIconTray from './components/SIconTray.vue'
import SInput from './components/SInput.vue'
import SMetricCard from './components/SMetricCard.vue'
import SMiniBars from './components/SMiniBars.vue'
import SSectionLabel from './components/SSectionLabel.vue'
import SSegmentedControl from './components/SSegmentedControl.vue'
import SSelect from './components/SSelect.vue'
import SSkeleton from './components/SSkeleton.vue'
import SSparkline from './components/SSparkline.vue'
import SStatStrip from './components/SStatStrip.vue'
import STable from './components/STable.vue'
import STextarea from './components/STextarea.vue'
import SThemeToggle from './components/SThemeToggle.vue'
import STickScale from './components/STickScale.vue'
import SToggle from './components/SToggle.vue'
import SToast from './components/SToast.vue'
import SWizardStepper from './components/SWizardStepper.vue'

/** Structural wrapper around a vue-i18n `I18n` instance (keeps generics out). */
interface I18nHolder {
  global: SomaUiI18n
}

export interface SomaUiOptions {
  /**
   * The host app's vue-i18n instance (or bare composer) whose catalogs must
   * include the soma-ui component strings — merge them with
   * `withSomaUiMessages`. When omitted, soma-ui creates its own instance.
   */
  i18n?: SomaUiI18n | I18nHolder
  /** Locale for the built-in i18n instance when `i18n` is not supplied. */
  locale?: SomaUiLocale
}

function isComposer(value: SomaUiI18n | I18nHolder): value is SomaUiI18n {
  return 't' in value && typeof value.t === 'function'
}

function resolveComposer(options: SomaUiOptions): SomaUiI18n {
  const i18n = options.i18n
  if (!i18n) return createSomaUiI18n({ locale: options.locale })
  return isComposer(i18n) ? i18n : i18n.global
}

const components: Record<string, Component> = {
  SBadge,
  SButton,
  SCard,
  SCheckbox,
  SCombobox,
  SDialog,
  SField,
  SFilterChips,
  SGauge,
  SHeatStrip,
  SHistogram,
  SIconTray,
  SInput,
  SMetricCard,
  SMiniBars,
  SSectionLabel,
  SSegmentedControl,
  SSelect,
  SSkeleton,
  SSparkline,
  SStatStrip,
  STable,
  STextarea,
  SThemeToggle,
  STickScale,
  SToggle,
  SToast,
  SWizardStepper,
}

/**
 * Installs the soma-ui design system: provides the i18n composer and a toast
 * store, and registers every S* component globally. Components remain fully
 * usable via direct imports without installing this plugin.
 */
export const SomaUi: Plugin = {
  install(app: App, options?: SomaUiOptions) {
    app.provide(somaUiI18nKey, resolveComposer(options ?? {}))
    app.provide(toastKey, createToastStore())
    for (const [name, component] of Object.entries(components)) {
      app.component(name, component)
    }
  },
}
