/**
 * Combobox behaviour (WAI-ARIA combobox pattern): popup state, typeahead
 * filtering, async option loading with out-of-order protection, label
 * resolution for the selected value, and keyboard navigation.
 *
 * Extracted from `SCombobox.vue` under the REQ-QUAL-04 650-line cap; the SFC
 * keeps presentation (template + styles) and field-context wiring only. The
 * composable is DOM-agnostic except for the document-level click-outside
 * listener it installs around the root element it owns.
 */
import {
  computed,
  onBeforeUnmount,
  onMounted,
  ref,
  useId,
  watch,
  type ComputedRef,
  type Ref,
} from 'vue'
import type { SOption } from '../types'

/**
 * Behavioural input; satisfied by the combobox's props object. The
 * composable only reads it — never mutates it.
 */
export interface SComboboxSource {
  modelValue?: string | number | null
  /** Static option list (client-side filtering). */
  options?: SOption[]
  /** Async option loader (server-side filtering; receives the typed query). */
  loadOptions?: (query: string) => Promise<SOption[]>
  disabled?: boolean
}

export interface UseComboboxResult {
  /** Root wrapper element; the click-outside listener is scoped to it. */
  rootEl: Ref<HTMLElement | null>
  listboxId: string
  optionId: (index: number) => string
  open: Ref<boolean>
  query: Ref<string>
  activeIndex: Ref<number>
  loading: Ref<boolean>
  /** Value shown in the input: the query while typing, else the selection. */
  inputValue: ComputedRef<string>
  activeDescendant: ComputedRef<string | undefined>
  filteredOptions: ComputedRef<SOption[]>
  isSelected: (option: SOption) => boolean
  selectOption: (option: SOption) => void
  clear: () => void
  openPopup: () => void
  closePopup: () => void
  onInput: (event: Event) => void
  onClick: () => void
  onKeydown: (event: KeyboardEvent) => void
  onOptionMouseenter: (index: number, option: SOption) => void
}

/**
 * Creates the combobox state machine. `onUpdate` reports every value change
 * the combobox initiates (selection or clearing) so the host can emit it.
 */
export function useCombobox(
  source: SComboboxSource,
  onUpdate: (value: string | number | null) => void,
): UseComboboxResult {
  /* Stable ids for the listbox and its options (WAI-ARIA combobox pattern). */
  const uid = useId()
  const listboxId = `${uid}-listbox`
  function optionId(index: number): string {
    return `${uid}-option-${index}`
  }

  /* -------------------------------------------------------------- state */
  const rootEl = ref<HTMLElement | null>(null)
  const open = ref(false)
  const query = ref('')
  const activeIndex = ref(-1)
  const loading = ref(false)
  const asyncOptions = ref<SOption[]>([])
  const selectedLabel = ref('')
  let fetchSeq = 0
  let resolveSeq = 0

  const sourceOptions = computed<SOption[]>(() => source.options ?? asyncOptions.value)

  const filteredOptions = computed<SOption[]>(() => {
    if (source.loadOptions) return sourceOptions.value
    const q = query.value.trim().toLowerCase()
    if (!q) return sourceOptions.value
    return sourceOptions.value.filter((option) => option.label.toLowerCase().includes(q))
  })

  const inputValue = computed(() => (open.value ? query.value : selectedLabel.value))
  const activeDescendant = computed(() =>
    open.value && activeIndex.value >= 0 ? optionId(activeIndex.value) : undefined,
  )

  function isSelected(option: SOption): boolean {
    return source.modelValue !== null && String(option.value) === String(source.modelValue)
  }

  function firstEnabledIndex(options: SOption[]): number {
    return options.findIndex((option) => !option.disabled)
  }

  function lastEnabledIndex(): number {
    const options = filteredOptions.value
    for (let index = options.length - 1; index >= 0; index -= 1) {
      const option = options[index]
      if (option && !option.disabled) return index
    }
    return -1
  }

  function nextEnabledIndex(direction: 1 | -1): number {
    const options = filteredOptions.value
    let index = activeIndex.value + direction
    while (index >= 0 && index < options.length) {
      const option = options[index]
      if (option && !option.disabled) return index
      index += direction
    }
    return activeIndex.value
  }

  /* Keep the visual focus on the first candidate whenever the list changes. */
  watch([open, filteredOptions], ([isOpen]) => {
    activeIndex.value = isOpen ? firstEnabledIndex(filteredOptions.value) : -1
  })

  /* ------------------------------------------------------ option loading */
  async function fetchOptions(q: string): Promise<void> {
    if (!source.loadOptions) return
    const seq = ++fetchSeq
    loading.value = true
    try {
      const result = await source.loadOptions(q)
      if (seq !== fetchSeq) return
      asyncOptions.value = result
    } catch {
      if (seq !== fetchSeq) return
      asyncOptions.value = []
    } finally {
      if (seq === fetchSeq) loading.value = false
    }
  }

  /* ------------------------------------------------ selection & label sync */
  function lookupLabel(value: string | number | null | undefined): string | null {
    if (value === null || value === '' || value === undefined) return null
    const match = sourceOptions.value.find((option) => String(option.value) === String(value))
    return match ? match.label : null
  }

  watch(
    () => source.modelValue,
    async (value) => {
      const direct = lookupLabel(value)
      if (direct !== null) {
        selectedLabel.value = direct
        return
      }
      if (value === null || value === '' || value === undefined) {
        selectedLabel.value = ''
        return
      }
      if (source.loadOptions) {
        const seq = ++resolveSeq
        const result = await source.loadOptions('')
        if (seq !== resolveSeq) return
        asyncOptions.value = result
        const match = result.find((option) => String(option.value) === String(value))
        selectedLabel.value = match ? match.label : String(value)
      } else {
        selectedLabel.value = String(value)
      }
    },
    { immediate: true },
  )

  // Options can arrive after the value was set externally; refresh the label.
  watch(sourceOptions, () => {
    const direct = lookupLabel(source.modelValue)
    if (direct !== null) selectedLabel.value = direct
  })

  function selectOption(option: SOption): void {
    if (option.disabled) return
    selectedLabel.value = option.label
    onUpdate(option.value)
    closePopup()
  }

  function clear(): void {
    onUpdate(null)
    selectedLabel.value = ''
    query.value = ''
    activeIndex.value = -1
    if (open.value && source.loadOptions) void fetchOptions('')
  }

  /* ------------------------------------------------------------ open/close */
  function openPopup(): void {
    if (source.disabled) return
    query.value = ''
    open.value = true
    if (source.loadOptions) void fetchOptions('')
  }

  function closePopup(): void {
    open.value = false
    query.value = ''
    activeIndex.value = -1
  }

  function onInput(event: Event): void {
    const value = (event.target as HTMLInputElement).value
    query.value = value
    if (!open.value) open.value = true
    if (source.loadOptions) void fetchOptions(value)
  }

  function onClick(): void {
    if (!open.value) openPopup()
  }

  function onOptionMouseenter(index: number, option: SOption): void {
    if (option.disabled) return
    activeIndex.value = index
  }

  /* -------------------------------------------------------------- keyboard */
  function onKeydown(event: KeyboardEvent): void {
    if (source.disabled) return
    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault()
        if (!open.value) {
          openPopup()
        } else if (!event.altKey) {
          activeIndex.value = nextEnabledIndex(1)
        }
        break
      case 'ArrowUp':
        event.preventDefault()
        if (!open.value) {
          openPopup()
        } else if (event.altKey) {
          closePopup()
        } else {
          activeIndex.value = nextEnabledIndex(-1)
        }
        break
      case 'Home':
        if (!open.value) break
        event.preventDefault()
        activeIndex.value = firstEnabledIndex(filteredOptions.value)
        break
      case 'End':
        if (!open.value) break
        event.preventDefault()
        activeIndex.value = lastEnabledIndex()
        break
      case 'Enter':
        if (!open.value) break
        event.preventDefault()
        {
          const option = filteredOptions.value[activeIndex.value]
          if (option && !option.disabled) selectOption(option)
        }
        break
      case 'Escape':
        if (open.value) {
          event.preventDefault()
          closePopup()
        }
        break
      case 'Tab':
        if (open.value) closePopup()
        break
      default:
        break
    }
  }

  /* ---------------------------------------------------------- click outside */
  function onDocumentMousedown(event: MouseEvent): void {
    if (!open.value) return
    const target = event.target
    if (target instanceof Node && rootEl.value && !rootEl.value.contains(target)) {
      closePopup()
    }
  }

  onMounted(() => {
    document.addEventListener('mousedown', onDocumentMousedown)
  })

  onBeforeUnmount(() => {
    document.removeEventListener('mousedown', onDocumentMousedown)
  })

  return {
    rootEl,
    listboxId,
    optionId,
    open,
    query,
    activeIndex,
    loading,
    inputValue,
    activeDescendant,
    filteredOptions,
    isSelected,
    selectOption,
    clear,
    openPopup,
    closePopup,
    onInput,
    onClick,
    onKeydown,
    onOptionMouseenter,
  }
}
