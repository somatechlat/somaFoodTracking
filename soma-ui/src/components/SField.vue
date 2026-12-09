<script setup lang="ts">
import { computed, provide, useId } from 'vue'
import { fieldKey } from '../composables/fieldContext'

interface SFieldProps {
  label?: string
  hint?: string
  error?: string
  /** Id of the wrapped control; generated when omitted. */
  for?: string
}

const props = withDefaults(defineProps<SFieldProps>(), {
  label: undefined,
  hint: undefined,
  error: undefined,
  for: undefined,
})

const generatedId = useId()
const controlId = computed(() => props.for ?? generatedId)
const hintId = computed(() => `${controlId.value}-hint`)
const errorId = computed(() => `${controlId.value}-error`)

// While an error is shown it replaces the hint visually and semantically.
const describedBy = computed(() => {
  if (props.error) return errorId.value
  if (props.hint) return hintId.value
  return undefined
})
const invalid = computed(() => Boolean(props.error))

provide(fieldKey, { controlId, describedBy, invalid })
</script>

<template>
  <div class="s-field">
    <label v-if="props.label" class="s-field__label" :for="controlId">{{ props.label }}</label>
    <div class="s-field__control">
      <slot :id="controlId" :described-by="describedBy" :invalid="invalid" />
    </div>
    <p v-if="props.hint && !props.error" :id="hintId" class="s-field__hint">{{ props.hint }}</p>
    <p v-if="props.error" :id="errorId" class="s-field__error" role="alert">{{ props.error }}</p>
  </div>
</template>

<style scoped>
.s-field {
  display: flex;
  flex-direction: column;
  gap: var(--sft-space-1);
  font-family: var(--sft-font-sans);
}

.s-field__label {
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro);
  font-weight: var(--sft-weight-medium);
  letter-spacing: var(--sft-tracking-micro);
  text-transform: uppercase;
  color: var(--sft-text-muted);
}

.s-field__hint {
  margin: 0;
  font-size: var(--sft-font-size-xs);
  line-height: var(--sft-leading-normal);
  color: var(--sft-text-muted);
}

.s-field__error {
  margin: 0;
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-xs);
  letter-spacing: var(--sft-tracking-micro);
  text-transform: uppercase;
  line-height: var(--sft-leading-normal);
  color: var(--sft-danger-text);
}
</style>
