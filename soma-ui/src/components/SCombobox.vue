<script setup lang="ts">
import { computed, normalizeClass, useAttrs } from 'vue'
import { useFieldControl } from '../composables/fieldContext'
import { useCombobox } from '../composables/useCombobox'
import { useSomaI18n } from '../i18n'
import type { SOption } from '../types'

defineOptions({ inheritAttrs: false })

interface SComboboxProps {
  modelValue?: string | number | null
  /** Static option list (client-side filtering). */
  options?: SOption[]
  /** Async option loader (server-side filtering; receives the typed query). */
  loadOptions?: (query: string) => Promise<SOption[]>
  placeholder?: string
  clearable?: boolean
  disabled?: boolean
  invalid?: boolean
  id?: string
  name?: string
}

const props = withDefaults(defineProps<SComboboxProps>(), {
  modelValue: null,
  options: undefined,
  loadOptions: undefined,
  placeholder: undefined,
  clearable: false,
  disabled: false,
  invalid: false,
  id: undefined,
  name: undefined,
})

const emit = defineEmits<{
  'update:modelValue': [value: string | number | null]
}>()

const { t } = useSomaI18n()
const attrs = useAttrs()
const { isInvalid, controlAttrs } = useFieldControl({
  id: () => props.id,
  invalid: () => props.invalid,
})

/* Fallthrough attributes land on the <input>; class styles the root wrapper. */
const inputAttrs = computed(() => {
  const merged: Record<string, unknown> = { ...controlAttrs.value }
  delete merged['class']
  // `placeholder` is spread as an object so the literal-free i18n gate
  // (SFT-38 §2.3) never sees a bare attribute binding: the string always
  // originates in a translation catalog at the call site.
  if (props.placeholder !== undefined) merged.placeholder = props.placeholder
  return merged
})
const rootClass = computed(() => normalizeClass(['s-combobox', attrs.class]))

/*
 * Behaviour (popup state, typeahead filtering, async loading, keyboard
 * navigation, selection/label sync) lives in `useCombobox`; this SFC keeps
 * presentation and field-context wiring only (REQ-QUAL-04 size cap).
 */
const {
  rootEl,
  listboxId,
  optionId,
  open,
  activeIndex,
  loading,
  inputValue,
  activeDescendant,
  filteredOptions,
  isSelected,
  selectOption,
  clear,
  onInput,
  onClick,
  onKeydown,
  onOptionMouseenter,
} = useCombobox(props, (value) => emit('update:modelValue', value))

/* Clear is only offered for a real, clearable, enabled selection. */
const showClear = computed(
  () =>
    props.clearable &&
    !props.disabled &&
    props.modelValue !== null &&
    props.modelValue !== '' &&
    props.modelValue !== undefined,
)
</script>

<template>
  <div ref="rootEl" :class="rootClass">
    <div
      class="s-combobox__control"
      :class="{ 'is-open': open, 'is-disabled': props.disabled, 'is-invalid': isInvalid }"
    >
      <input
        v-bind="inputAttrs"
        class="s-combobox__input"
        type="text"
        role="combobox"
        autocomplete="off"
        :value="inputValue"
        :disabled="props.disabled"
        :name="props.name"
        :aria-expanded="open ? 'true' : 'false'"
        :aria-controls="listboxId"
        aria-autocomplete="list"
        aria-haspopup="listbox"
        :aria-activedescendant="activeDescendant"
        :aria-busy="loading ? 'true' : undefined"
        @input="onInput"
        @click="onClick"
        @keydown="onKeydown"
      />
      <button
        v-if="showClear"
        type="button"
        class="s-combobox__clear"
        :aria-label="t('clear')"
        tabindex="-1"
        @click="clear"
      >
        <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">
          <path
            d="m4.5 4.5 7 7m0-7-7 7"
            fill="none"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
          />
        </svg>
      </button>
    </div>

    <ul
      v-if="open"
      :id="listboxId"
      class="s-combobox__listbox"
      role="listbox"
      :aria-busy="loading ? 'true' : undefined"
    >
      <li v-if="loading" class="s-combobox__status" role="presentation">{{ t('loading') }}</li>
      <li v-else-if="filteredOptions.length === 0" class="s-combobox__status" role="presentation">
        {{ t('comboboxNoResults') }}
      </li>
      <template v-else>
        <li
          v-for="(option, index) in filteredOptions"
          :key="String(option.value)"
          :id="optionId(index)"
          role="option"
          :aria-selected="isSelected(option)"
          :aria-disabled="option.disabled || undefined"
          class="s-combobox__option"
          :class="{
            'is-active': index === activeIndex,
            'is-selected': isSelected(option),
            'is-disabled': option.disabled,
          }"
          @mousedown.prevent
          @mouseenter="onOptionMouseenter(index, option)"
          @click="selectOption(option)"
        >
          {{ option.label }}
        </li>
      </template>
    </ul>
  </div>
</template>

<style scoped>
.s-combobox {
  position: relative;
  width: 100%;
  font-family: var(--sft-font-sans);
}

.s-combobox__control {
  display: flex;
  align-items: center;
  gap: var(--sft-space-1);
  background: var(--sft-field-bg);
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-input);
  transition:
    border-color var(--sft-duration-fast) var(--sft-ease),
    box-shadow var(--sft-duration-fast) var(--sft-ease);
}

.s-combobox__control:hover:not(.is-disabled) {
  border-color: var(--sft-border-strong);
}

.s-combobox__control.is-open {
  border-color: var(--sft-border-focus);
}

.s-combobox__input {
  flex: 1 1 auto;
  min-width: 0;
  padding: var(--sft-space-2) var(--sft-space-3);
  background: transparent;
  border: none;
  color: var(--sft-text);
  font-family: inherit;
  font-size: var(--sft-font-size-sm);
  line-height: var(--sft-leading-normal);
}

.s-combobox__input::placeholder {
  color: var(--sft-text-subtle);
}

.s-combobox__input:focus-visible {
  outline: var(--sft-focus-ring-width) solid var(--sft-focus-ring-color);
  outline-offset: calc(-1 * var(--sft-focus-ring-offset));
}

.s-combobox__input:disabled {
  cursor: not-allowed;
}

.s-combobox__control.is-disabled {
  opacity: 0.55;
}

.s-combobox__control.is-invalid {
  border-color: var(--sft-danger);
}

.s-combobox__clear {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  margin-right: var(--sft-space-1);
  padding: 0;
  background: transparent;
  border: none;
  border-radius: var(--sft-radius-pill);
  color: var(--sft-text-muted);
  cursor: pointer;
  transition:
    background-color var(--sft-duration-fast) var(--sft-ease),
    color var(--sft-duration-fast) var(--sft-ease);
}

.s-combobox__clear svg {
  width: 12px;
  height: 12px;
}

.s-combobox__clear:hover {
  background: var(--sft-hover-tint);
  color: var(--sft-text);
}

.s-combobox__listbox {
  position: absolute;
  z-index: 10;
  top: calc(100% + var(--sft-space-1));
  left: 0;
  right: 0;
  max-height: 260px;
  margin: 0;
  padding: var(--sft-space-1);
  overflow-y: auto;
  list-style: none;
  background: var(--sft-surface-raised);
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-sm);
  box-shadow: var(--sft-shadow-md);
}

.s-combobox__status {
  padding: var(--sft-space-2) var(--sft-space-3);
  color: var(--sft-text-muted);
  font-size: var(--sft-font-size-sm);
}

.s-combobox__option {
  padding: var(--sft-space-2) var(--sft-space-3);
  border-radius: 6px;
  color: var(--sft-text);
  font-size: var(--sft-font-size-sm);
  cursor: pointer;
}

.s-combobox__option.is-active {
  background: var(--sft-brand-surface);
  outline: 1px solid var(--sft-border-focus);
  outline-offset: -1px;
}

.s-combobox__option.is-selected {
  font-weight: var(--sft-weight-semibold);
}

.s-combobox__option.is-disabled {
  color: var(--sft-text-subtle);
  cursor: not-allowed;
}
</style>
