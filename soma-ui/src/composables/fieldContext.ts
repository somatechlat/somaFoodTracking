import { computed, inject, useAttrs, type ComputedRef, type InjectionKey } from 'vue'

/**
 * SField ↔ control wiring. SField provides a context with the control id and
 * the hint/error description ids; SInput, STextarea, SSelect and SCombobox
 * inject it so every control is labeled and described without manual ARIA.
 */
export interface FieldContext {
  /** Id of the control the field's `<label for>` points at. */
  controlId: ComputedRef<string>
  /** Ids the control must reference via `aria-describedby`, if any. */
  describedBy: ComputedRef<string | undefined>
  /** Whether the field is in an error state. */
  invalid: ComputedRef<boolean>
}

export const fieldKey: InjectionKey<FieldContext> = Symbol('soma-ui-field')

export interface FieldControlOptions {
  /** Getter for the control's own `id` prop (takes precedence over the field). */
  id?: () => string | undefined
  /** Getter for the control's own `invalid` prop. */
  invalid?: () => boolean
}

export interface FieldControl {
  /** Effective id for the control element. */
  controlId: ComputedRef<string | undefined>
  /** Effective invalid state (control prop or field error). */
  isInvalid: ComputedRef<boolean>
  /** Merged fallthrough attributes (class, aria-*, id, …) for the control element. */
  controlAttrs: ComputedRef<Record<string, unknown>>
}

/**
 * Merges a control's props with its surrounding SField context and the
 * component's fallthrough attributes into one set of element attributes.
 * Components using this must set `inheritAttrs: false`.
 */
export function useFieldControl(options: FieldControlOptions = {}): FieldControl {
  const attrs = useAttrs()
  const field = inject(fieldKey, null)

  const controlId = computed(() => options.id?.() ?? field?.controlId.value)
  const isInvalid = computed(() => Boolean(options.invalid?.() || field?.invalid.value))

  const controlAttrs = computed<Record<string, unknown>>(() => {
    const merged: Record<string, unknown> = { ...attrs }
    if (controlId.value !== undefined) {
      merged['id'] = controlId.value
    }
    const described: string[] = []
    const attrDescribed = attrs['aria-describedby']
    if (typeof attrDescribed === 'string' && attrDescribed.length > 0) {
      described.push(attrDescribed)
    }
    const fieldDescribed = field?.describedBy.value
    if (fieldDescribed !== undefined) {
      described.push(fieldDescribed)
    }
    if (described.length > 0) {
      merged['aria-describedby'] = described.join(' ')
    }
    if (isInvalid.value) {
      merged['aria-invalid'] = 'true'
    }
    return merged
  })

  return { controlId, isInvalid, controlAttrs }
}
