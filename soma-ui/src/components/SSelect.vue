<script setup lang="ts">
import { computed } from 'vue'
import { useFieldControl } from '../composables/fieldContext'
import { useSomaI18n } from '../i18n'
import type { SOption } from '../types'

defineOptions({ inheritAttrs: false })

interface SSelectProps {
  modelValue?: string | number | null
  options?: SOption[]
  placeholder?: string
  disabled?: boolean
  invalid?: boolean
  id?: string
  name?: string
}

const props = withDefaults(defineProps<SSelectProps>(), {
  modelValue: null,
  options: undefined,
  placeholder: undefined,
  disabled: false,
  invalid: false,
  id: undefined,
  name: undefined,
})

const emit = defineEmits<{
  'update:modelValue': [value: string | number | null]
}>()

const { t } = useSomaI18n()
const { isInvalid, controlAttrs } = useFieldControl({
  id: () => props.id,
  invalid: () => props.invalid,
})

const selectValue = computed(() => (props.modelValue === null ? '' : String(props.modelValue)))
const placeholderText = computed(() => props.placeholder ?? t('selectPlaceholder'))

function onChange(event: Event): void {
  const raw = (event.target as HTMLSelectElement).value
  if (raw === '') {
    emit('update:modelValue', null)
    return
  }
  const match = props.options?.find((option) => String(option.value) === raw)
  emit('update:modelValue', match ? match.value : raw)
}
</script>

<template>
  <div class="s-select">
    <select
      v-bind="controlAttrs"
      class="s-select__control"
      :class="{ 'is-invalid': isInvalid }"
      :value="selectValue"
      :disabled="props.disabled"
      :name="props.name"
      @change="onChange"
    >
      <option value="">{{ placeholderText }}</option>
      <option
        v-for="option in props.options"
        :key="String(option.value)"
        :value="String(option.value)"
        :disabled="option.disabled"
      >
        {{ option.label }}
      </option>
      <slot />
    </select>
    <span class="s-select__arrow" aria-hidden="true">
      <svg viewBox="0 0 16 16" focusable="false">
        <path
          d="m4 6 4 4 4-4"
          fill="none"
          stroke="currentColor"
          stroke-width="1.6"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
    </span>
  </div>
</template>

<style scoped>
.s-select {
  position: relative;
  display: inline-flex;
  width: 100%;
}

.s-select__control {
  width: 100%;
  box-sizing: border-box;
  padding: var(--sft-space-2) var(--sft-space-7) var(--sft-space-2) var(--sft-space-3);
  background: var(--sft-field-bg);
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-input);
  color: var(--sft-text);
  font-family: var(--sft-font-sans);
  font-size: var(--sft-font-size-sm);
  line-height: var(--sft-leading-normal);
  appearance: none;
  cursor: pointer;
  transition:
    border-color var(--sft-duration-fast) var(--sft-ease),
    box-shadow var(--sft-duration-fast) var(--sft-ease);
}

.s-select__control:hover:not(:disabled) {
  border-color: var(--sft-border-strong);
}

.s-select__control:focus-visible {
  outline: var(--sft-focus-ring-width) solid var(--sft-focus-ring-color);
  outline-offset: var(--sft-focus-ring-offset);
}

.s-select__control.is-invalid {
  border-color: var(--sft-danger);
}

.s-select__control:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.s-select__arrow {
  position: absolute;
  right: var(--sft-space-3);
  top: 50%;
  transform: translateY(-50%);
  display: inline-flex;
  color: var(--sft-text-muted);
  pointer-events: none;
}

.s-select__arrow svg {
  width: 14px;
  height: 14px;
}
</style>
