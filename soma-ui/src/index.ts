/**
 * soma-ui — the SomaFoodTracking design system (SFT-38 §2).
 *
 * The stylesheet (Tailwind utilities + design tokens + component styles) is
 * bundled with the entry point; it can also be imported explicitly:
 * `import 'soma-ui/style.css'`. Tokens are CSS custom properties (`--sft-*`);
 * Tailwind utilities for them are generated from the same source
 * (bg-surface, text-muted, rounded-md, …).
 */
import './styles.css'

export * from './types'

export {
  createSomaUiI18n,
  defaultSomaUiI18n,
  somaUiI18nKey,
  somaUiMessages,
  useSomaI18n,
  withSomaUiMessages,
  type CreateSomaUiI18nOptions,
  type SomaUiI18n,
  type SomaUiLocale,
  type SomaUiMessageCatalog,
} from './i18n'

export {
  createToastStore,
  defaultToastStore,
  toastKey,
  useToast,
  type ToastStore,
  type ToastStoreOptions,
} from './components/toast'

export {
  fieldKey,
  useFieldControl,
  type FieldContext,
  type FieldControl,
  type FieldControlOptions,
} from './composables/fieldContext'

export { SomaUi, type SomaUiOptions } from './plugin'

export { default as SBadge } from './components/SBadge.vue'
export { default as SButton } from './components/SButton.vue'
export { default as SCard } from './components/SCard.vue'
export { default as SCheckbox } from './components/SCheckbox.vue'
export { default as SCombobox } from './components/SCombobox.vue'
export { default as SDialog } from './components/SDialog.vue'
export { default as SField } from './components/SField.vue'
export { default as SFilterChips } from './components/SFilterChips.vue'
export { default as SGauge } from './components/SGauge.vue'
export { default as SHistogram } from './components/SHistogram.vue'
export { default as SHeatStrip } from './components/SHeatStrip.vue'
export { default as SIconTray } from './components/SIconTray.vue'
export { default as SInput } from './components/SInput.vue'
export { default as SMetricCard } from './components/SMetricCard.vue'
export { default as SMiniBars } from './components/SMiniBars.vue'
export { default as SSectionLabel } from './components/SSectionLabel.vue'
export { default as SSegmentedControl } from './components/SSegmentedControl.vue'
export { default as SSelect } from './components/SSelect.vue'
export { default as SSkeleton } from './components/SSkeleton.vue'
export { default as SSparkline } from './components/SSparkline.vue'
export { default as SStatStrip } from './components/SStatStrip.vue'
export { default as STable } from './components/STable.vue'
export { default as STextarea } from './components/STextarea.vue'
export { default as SThemeToggle } from './components/SThemeToggle.vue'
export { default as STickScale } from './components/STickScale.vue'
export { default as SToggle } from './components/SToggle.vue'
export { default as SToast } from './components/SToast.vue'
export { default as SWizardStepper } from './components/SWizardStepper.vue'
