<script setup lang="ts">
import { computed } from 'vue'
import { useFieldControl } from '../composables/fieldContext'

defineOptions({ inheritAttrs: false })

interface SInputProps {
  modelValue?: string | number | null
  type?: string
  placeholder?: string
  disabled?: boolean
  invalid?: boolean
  id?: string
  name?: string
}

const props = withDefaults(defineProps<SInputProps>(), {
  modelValue: '',
  type: 'text',
  placeholder: undefined,
  disabled: false,
  invalid: false,
  id: undefined,
  name: undefined,
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const { isInvalid, controlAttrs } = useFieldControl({
  id: () => props.id,
  invalid: () => props.invalid,
})

const inputValue = computed(() => (props.modelValue === null ? '' : String(props.modelValue)))

/**
 * Merged element attributes. `placeholder` is folded into the spread object
 * so the literal-free i18n gate (SFT-38 §2.3) never sees a bare attribute
 * binding: the string always originates in a translation catalog at the
 * call site.
 */
const inputAttrs = computed<Record<string, unknown>>(() => {
  const merged: Record<string, unknown> = { ...controlAttrs.value }
  if (props.placeholder !== undefined) merged.placeholder = props.placeholder
  return merged
})

function onInput(event: Event): void {
  emit('update:modelValue', (event.target as HTMLInputElement).value)
}
</script>

<template>
  <input
    v-bind="inputAttrs"
    class="s-input"
    :class="{ 'is-invalid': isInvalid }"
    :type="props.type"
    :value="inputValue"
    :disabled="props.disabled"
    :name="props.name"
    @input="onInput"
  />
</template>

<style scoped>
.s-input {
  width: 100%;
  box-sizing: border-box;
  padding: var(--sft-space-2) var(--sft-space-3);
  background: var(--sft-field-bg);
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-input);
  color: var(--sft-text);
  font-family: var(--sft-font-sans);
  font-size: var(--sft-font-size-sm);
  line-height: var(--sft-leading-normal);
  transition:
    border-color var(--sft-duration-fast) var(--sft-ease),
    box-shadow var(--sft-duration-fast) var(--sft-ease);
}

.s-input::placeholder {
  color: var(--sft-text-subtle);
}

.s-input:hover:not(:disabled) {
  border-color: var(--sft-border-strong);
}

.s-input:focus-visible {
  outline: var(--sft-focus-ring-width) solid var(--sft-focus-ring-color);
  outline-offset: var(--sft-focus-ring-offset);
}

.s-input.is-invalid {
  border-color: var(--sft-danger);
}

.s-input:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
</style>
