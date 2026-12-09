<script setup lang="ts">
import { computed, useId } from 'vue'
import { useFieldControl } from '../composables/fieldContext'

interface SToggleProps {
  modelValue: boolean
  /** Visible label — pass a translated string. */
  label: string
  /** Optional hint rendered under the label. */
  hint?: string
  disabled?: boolean
  invalid?: boolean
  id?: string
  name?: string
}

const props = withDefaults(defineProps<SToggleProps>(), {
  hint: undefined,
  disabled: false,
  invalid: false,
  id: undefined,
  name: undefined,
})

const emit = defineEmits<{
  'update:modelValue': [on: boolean]
}>()

defineOptions({ inheritAttrs: false })

const { isInvalid, controlAttrs } = useFieldControl({
  id: () => props.id,
  invalid: () => props.invalid,
})

const hintId = `${useId()}-hint`

/** Single computed attr set so the i18n gate never sees bare bindings. */
const inputAttrs = computed<Record<string, unknown>>(() => {
  const merged: Record<string, unknown> = { ...controlAttrs.value }
  delete merged['class']
  const described = [merged['aria-describedby'], props.hint !== undefined ? hintId : undefined]
    .filter((value): value is string => typeof value === 'string' && value.length > 0)
  if (described.length > 0) merged['aria-describedby'] = described.join(' ')
  return merged
})

function onChange(event: Event): void {
  emit('update:modelValue', (event.target as HTMLInputElement).checked)
}
</script>

<template>
  <label
    class="s-toggle"
    :class="{ 'is-on': props.modelValue, 'is-disabled': props.disabled, 'is-invalid': isInvalid }"
  >
    <!-- Native checkbox semantics with the switch role (WAI-ARIA). -->
    <input
      v-bind="inputAttrs"
      class="s-toggle__input"
      type="checkbox"
      role="switch"
      :checked="props.modelValue"
      :disabled="props.disabled"
      :name="props.name"
      @change="onChange"
    />
    <span class="s-toggle__track" aria-hidden="true">
      <span class="s-toggle__knob"></span>
    </span>
    <span class="s-toggle__text">
      <span class="s-toggle__label">{{ props.label }}</span>
      <span v-if="props.hint" :id="hintId" class="s-toggle__hint">{{ props.hint }}</span>
    </span>
  </label>
</template>

<style scoped>
.s-toggle {
  position: relative;
  display: inline-flex;
  align-items: flex-start;
  gap: var(--sft-space-3);
  font-family: var(--sft-font-sans);
  font-size: var(--sft-font-size-sm);
  line-height: var(--sft-leading-normal);
  color: var(--sft-text);
  cursor: pointer;
}

.s-toggle__input {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
  border: none;
}

.s-toggle__track {
  display: inline-flex;
  align-items: center;
  flex: none;
  width: 40px;
  height: 22px;
  margin-top: 1px;
  padding: 2px;
  background: var(--sft-field-bg);
  border: 1px solid var(--sft-border-strong);
  border-radius: var(--sft-radius-pill);
  transition:
    background-color var(--sft-duration-base) var(--sft-ease),
    background-image var(--sft-duration-base) var(--sft-ease),
    border-color var(--sft-duration-base) var(--sft-ease);
}

.s-toggle__knob {
  width: 16px;
  height: 16px;
  border-radius: var(--sft-radius-full);
  background: var(--sft-text-subtle);
  transform: translateX(0);
  transition:
    transform var(--sft-duration-base) var(--sft-ease),
    background-color var(--sft-duration-base) var(--sft-ease);
}

/* On: brand track + white knob (§2.2). */
.s-toggle.is-on .s-toggle__track {
  background: var(--sft-accent-gradient);
  border-color: var(--sft-accent);
}

.s-toggle.is-on .s-toggle__knob {
  background: var(--sft-accent-fg);
  transform: translateX(18px);
}

.s-toggle__input:focus-visible + .s-toggle__track {
  outline: var(--sft-focus-ring-width) solid var(--sft-focus-ring-color);
  outline-offset: var(--sft-focus-ring-offset);
}

.s-toggle.is-invalid .s-toggle__track {
  border-color: var(--sft-danger);
}

.s-toggle.is-disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.s-toggle__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.s-toggle__label {
  font-weight: var(--sft-weight-medium);
}

.s-toggle__hint {
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro-sm);
  letter-spacing: var(--sft-tracking-micro);
  color: var(--sft-text-muted);
}

@media (prefers-reduced-motion: reduce) {
  .s-toggle__track,
  .s-toggle__knob {
    transition-duration: 1ms;
  }
}
</style>
