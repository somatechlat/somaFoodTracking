<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'
import type { SFilterChip } from '../types'

interface SFilterChipsProps {
  chips: SFilterChip[]
  /** Selected filter values (controlled, multi-select). */
  modelValue: string[]
  /** Group label; defaults to the translated `filterChipsLabel` string. */
  label?: string
  /** Restrict the selection to a single value. */
  single?: boolean
  disabled?: boolean
}

const props = withDefaults(defineProps<SFilterChipsProps>(), {
  label: undefined,
  single: false,
  disabled: false,
})

const emit = defineEmits<{
  'update:modelValue': [values: string[]]
}>()

const { t } = useSomaI18n()

const selected = computed(() => new Set(props.modelValue))

/** Group label always resolves through a translation catalog. */
const groupAttrs = computed<Record<string, unknown>>(() => ({
  'aria-label': props.label ?? t('filterChipsLabel'),
}))

function isActive(chip: SFilterChip): boolean {
  return selected.value.has(chip.value)
}

function toggle(chip: SFilterChip): void {
  if (props.disabled || chip.disabled) return
  if (props.single) {
    emit('update:modelValue', isActive(chip) ? [] : [chip.value])
    return
  }
  const next = props.modelValue.filter((value) => value !== chip.value)
  if (!isActive(chip)) next.push(chip.value)
  emit('update:modelValue', next)
}
</script>

<template>
  <div class="s-filter-chips" role="group" v-bind="groupAttrs" :class="{ 'is-disabled': props.disabled }">
    <button
      v-for="chip in props.chips"
      :key="chip.value"
      type="button"
      class="s-filter-chip s-focus-ring"
      :class="{ 'is-active': isActive(chip) }"
      :aria-pressed="isActive(chip) ? 'true' : 'false'"
      :disabled="props.disabled || chip.disabled"
      @click="toggle(chip)"
    >
      <span class="s-filter-chip__label">{{ chip.label }}</span>
      <span v-if="chip.count !== undefined" class="s-filter-chip__count">{{ chip.count }}</span>
    </button>
  </div>
</template>

<style scoped>
.s-filter-chips {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sft-space-2);
}

.s-filter-chip {
  display: inline-flex;
  align-items: center;
  gap: var(--sft-space-2);
  padding: var(--sft-space-2) var(--sft-space-3);
  background: transparent;
  border: 1px solid var(--sft-border-strong);
  border-radius: var(--sft-radius-pill);
  color: var(--sft-text-muted);
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro-sm);
  font-weight: var(--sft-weight-medium);
  letter-spacing: var(--sft-tracking-micro);
  text-transform: uppercase;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color var(--sft-duration-base) var(--sft-ease),
    border-color var(--sft-duration-base) var(--sft-ease),
    color var(--sft-duration-base) var(--sft-ease);
}

.s-filter-chip:hover:not(:disabled) {
  border-color: var(--sft-accent);
  color: var(--sft-accent-text);
}

/* Active pills are solid brand pills (§2.1). */
.s-filter-chip.is-active {
  background: var(--sft-accent-gradient);
  border-color: var(--sft-accent);
  color: var(--sft-accent-fg);
}

.s-filter-chip:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.s-filter-chip__count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  padding: 0 var(--sft-space-1);
  border-radius: var(--sft-radius-pill);
  background: var(--sft-hover-tint);
  color: inherit;
  font-variant-numeric: tabular-nums;
}

.s-filter-chip.is-active .s-filter-chip__count {
  background: var(--sft-accent-fg-tint);
}

@media (prefers-reduced-motion: reduce) {
  .s-filter-chip {
    transition-duration: 1ms;
  }
}
</style>
