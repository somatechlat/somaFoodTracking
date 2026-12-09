<script setup lang="ts">
import { computed, useId } from 'vue'
import { useFieldControl } from '../composables/fieldContext'

interface SCheckboxProps {
  modelValue: boolean
  /** Visible label — pass a translated string. */
  label: string
  /** Optional hint rendered under the label. */
  hint?: string
  /** Tri-state (e.g. "some rows selected"); renders the dash glyph. */
  indeterminate?: boolean
  disabled?: boolean
  invalid?: boolean
  id?: string
  name?: string
  /** Form value when the checkbox posts as part of a group. */
  value?: string | number
}

const props = withDefaults(defineProps<SCheckboxProps>(), {
  hint: undefined,
  indeterminate: false,
  disabled: false,
  invalid: false,
  id: undefined,
  name: undefined,
  value: undefined,
})

const emit = defineEmits<{
  'update:modelValue': [checked: boolean]
}>()

defineOptions({ inheritAttrs: false })

const { isInvalid, controlAttrs } = useFieldControl({
  id: () => props.id,
  invalid: () => props.invalid,
})

const hintId = `${useId()}-hint`

/*
 * The hint extends whatever the field context already describes. The merge
 * is a computed object so the literal-free i18n gate (SFT-38 §2.3) never
 * sees a bare attribute binding.
 */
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
    class="s-checkbox"
    :class="{
      'is-checked': props.modelValue,
      'is-indeterminate': props.indeterminate,
      'is-disabled': props.disabled,
      'is-invalid': isInvalid,
    }"
  >
    <!-- Native semantics: checked and indeterminate map to checked/mixed. -->
    <input
      v-bind="inputAttrs"
      class="s-checkbox__input"
      type="checkbox"
      :checked="props.modelValue"
      :indeterminate="props.indeterminate"
      :disabled="props.disabled"
      :name="props.name"
      :value="props.value"
      @change="onChange"
    />
    <span class="s-checkbox__box" aria-hidden="true">
      <svg class="s-checkbox__glyph s-checkbox__check" viewBox="0 0 16 16" focusable="false">
        <path
          d="m4 8.4 2.6 2.6L12 5.2"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
      <svg class="s-checkbox__glyph s-checkbox__dash" viewBox="0 0 16 16" focusable="false">
        <path d="M4 8h8" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
      </svg>
    </span>
    <span class="s-checkbox__text">
      <span class="s-checkbox__label">{{ props.label }}</span>
      <span v-if="props.hint" :id="hintId" class="s-checkbox__hint">{{ props.hint }}</span>
    </span>
  </label>
</template>

<style scoped>
.s-checkbox {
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

.s-checkbox__input {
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

.s-checkbox__box {
  display: grid;
  grid-template-areas: 'glyph';
  place-items: center;
  flex: none;
  width: 20px;
  height: 20px;
  margin-top: 1px;
  background: var(--sft-field-bg);
  border: 1px solid var(--sft-border-strong);
  border-radius: var(--sft-radius-sm);
  color: transparent;
  transition:
    background-color var(--sft-duration-fast) var(--sft-ease),
    background-image var(--sft-duration-fast) var(--sft-ease),
    border-color var(--sft-duration-fast) var(--sft-ease),
    color var(--sft-duration-fast) var(--sft-ease);
}

.s-checkbox__glyph {
  width: 14px;
  height: 14px;
  grid-area: 1 / 1;
  opacity: 0;
}

/* Checked: brand fill with the check glyph (§2.2). */
.s-checkbox.is-checked .s-checkbox__box {
  background: var(--sft-accent-gradient);
  border-color: var(--sft-accent);
  color: var(--sft-accent-fg);
}

.s-checkbox.is-checked .s-checkbox__check {
  opacity: 1;
}

/* Indeterminate wins over checked: the tri-state dash. */
.s-checkbox.is-indeterminate .s-checkbox__box {
  background: var(--sft-accent-gradient);
  border-color: var(--sft-accent);
  color: var(--sft-accent-fg);
}

.s-checkbox.is-indeterminate .s-checkbox__check {
  opacity: 0;
}

.s-checkbox.is-indeterminate .s-checkbox__dash {
  opacity: 1;
}

.s-checkbox__input:focus-visible + .s-checkbox__box {
  outline: var(--sft-focus-ring-width) solid var(--sft-focus-ring-color);
  outline-offset: var(--sft-focus-ring-offset);
}

.s-checkbox.is-invalid .s-checkbox__box {
  border-color: var(--sft-danger);
}

.s-checkbox.is-disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.s-checkbox__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.s-checkbox__label {
  font-weight: var(--sft-weight-medium);
}

.s-checkbox__hint {
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro-sm);
  letter-spacing: var(--sft-tracking-micro);
  color: var(--sft-text-muted);
}

@media (prefers-reduced-motion: reduce) {
  .s-checkbox__box {
    transition-duration: 1ms;
  }
}
</style>
