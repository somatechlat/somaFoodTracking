/**
 * Shared public types for the soma-ui design system (SFT-38 §2).
 */

/** An option for SSelect and SCombobox. */
export interface SOption {
  value: string | number
  label: string
  disabled?: boolean
}

/** Text alignment for an STable column. */
export type STableAlign = 'left' | 'center' | 'right'

/** Sort direction for STable. */
export type STableSortDir = 'asc' | 'desc'

/** Cell rendering recipe for an STable column (SFT-38 §2.1 table styles). */
export type STableColumnType = 'text' | 'number' | 'checkbox' | 'chip'

/** Column definition for STable. */
export interface STableColumn {
  key: string
  label: string
  sortable?: boolean
  align?: STableAlign
  /** Cell recipe; `number` renders tabular numerals, `chip` renders an SBadge. */
  type?: STableColumnType
  /** Per-value tone map for `chip` columns. */
  tones?: Record<string, STone>
}

/** A row for STable. */
export type STableRow = Record<string, unknown>

/** Visual tone for SBadge and toasts. */
export type STone = 'ok' | 'warn' | 'danger' | 'neutral'

/** Toast variants exposed by useToast(). */
export type ToastTone = 'success' | 'error' | 'info'

/** A rendered toast entry. */
export interface ToastItem {
  id: string
  tone: ToastTone
  message: string
}

/** Theme modes (SFT-38 §2.1). Applied by the host via `data-theme` on <html>. */
export type STheme = 'dark' | 'light'

/** A small comparison figure rendered under an SMetricCard's headline value. */
export interface SMetricStat {
  /** Mono micro label. */
  label: string
  /** Figure text; rendered with tabular numerals. */
  value: string
  /** Tone chip for the figure. */
  tone?: STone
}

/** One option of an SSegmentedControl. */
export interface SSegment {
  value: string
  label: string
  /** Optional status dot shown before the label. */
  tone?: STone
  disabled?: boolean
}

/** One filter pill of an SFilterChips control. */
export interface SFilterChip {
  value: string
  label: string
  /** Items matching this filter (shown as a count when present). */
  count?: number
  disabled?: boolean
}

/** One action in an SIconTray. */
export interface SIconTrayItem {
  value: string
  /** Accessible name — pass a translated string. */
  label: string
  /** Optional keyboard hint rendered as a mono suffix. */
  hint?: string
  disabled?: boolean
}

/** One figure in an SStatStrip. */
export interface SStatItem {
  /** Mono micro label. */
  label: string
  /** Display numeral. */
  value: string
  /** Optional inline unit suffix (%, kg, …). */
  unit?: string
  /** Tone chip rendered beside the label. */
  tone?: STone
}

/** One labelled bar in an SMiniBars chart. */
export interface SMiniBarItem {
  label: string
  value: number
  /** `accent` highlights the bar in brand orange; default `neutral`. */
  tone?: 'accent' | 'neutral'
  /** Optional inline unit suffix shown after the value chip. */
  unit?: string
}

/** One step of an SWizardStepper. */
export interface SWizardStep {
  /** Stable key for list identity and host routing. */
  value: string
  /** Step title — pass a translated string. */
  label: string
  /**
   * Locks the step (e.g. validation failed). Unset steps follow the default
   * policy: steps ahead of `current` are disabled until reached.
   */
  disabled?: boolean
}
