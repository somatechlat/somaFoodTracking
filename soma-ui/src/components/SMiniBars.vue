<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'
import type { SMiniBarItem } from '../types'

interface SMiniBarsProps {
  items: SMiniBarItem[]
  /** Accessible label; defaults to the translated `chartComparison` summary. */
  label?: string
}

const props = withDefaults(defineProps<SMiniBarsProps>(), {
  label: undefined,
})

const { t } = useSomaI18n()

const maxValue = computed(() => {
  const values = props.items.map((item) => item.value).filter((value) => Number.isFinite(value))
  return values.length === 0 ? 0 : Math.max(...values)
})

const rows = computed(() =>
  props.items.map((item, index) => {
    const safe = Number.isFinite(item.value) ? item.value : 0
    return {
      index,
      label: item.label,
      value: item.value,
      unit: item.unit,
      // Bar width is real normalized data: value / max.
      width: maxValue.value === 0 ? 0 : (Math.max(safe, 0) / maxValue.value) * 100,
      accent: item.tone === 'accent',
    }
  }),
)

const chartAttrs = computed<Record<string, unknown>>(() => ({
  'aria-label': props.label ?? t('chartComparison', { count: props.items.length }),
}))
</script>

<template>
  <ul class="s-mini-bars" v-bind="chartAttrs">
    <!-- Each row is a real labelled datum; the list keeps it readable to AT. -->
    <li v-for="row in rows" :key="`${row.label}-${row.index}`" class="s-mini-bars__row">
      <span class="s-mini-bars__label s-mono-label">{{ row.label }}</span>
      <span class="s-mini-bars__track">
        <span
          class="s-mini-bars__bar"
          :class="{ 'is-accent': row.accent }"
          :style="{ width: `${row.width}%` }"
        ></span>
      </span>
      <span class="s-mini-bars__chip">
        <span class="s-mini-bars__value">{{ row.value }}</span>
        <span v-if="row.unit" class="s-mini-bars__unit">{{ row.unit }}</span>
      </span>
    </li>
  </ul>
</template>

<style scoped>
.s-mini-bars {
  display: flex;
  flex-direction: column;
  gap: var(--sft-space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}

.s-mini-bars__row {
  display: grid;
  grid-template-columns: minmax(64px, auto) 1fr auto;
  align-items: center;
  gap: var(--sft-space-3);
}

.s-mini-bars__label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.s-mini-bars__track {
  display: block;
  height: 10px;
  border-radius: var(--sft-radius-pill);
  background: var(--sft-viz-track);
  overflow: hidden;
}

.s-mini-bars__bar {
  display: block;
  height: 100%;
  border-radius: var(--sft-radius-pill);
  background: var(--sft-viz-bar);
  transition: width var(--sft-duration-slow) var(--sft-ease);
}

.s-mini-bars__bar.is-accent {
  background: var(--sft-accent);
}

.s-mini-bars__chip {
  display: inline-flex;
  align-items: baseline;
  gap: var(--sft-space-1);
  padding: 2px var(--sft-space-2);
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-pill);
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro-sm);
  font-variant-numeric: tabular-nums;
  color: var(--sft-text);
  white-space: nowrap;
}

.s-mini-bars__unit {
  color: var(--sft-text-muted);
}

@media (prefers-reduced-motion: reduce) {
  .s-mini-bars__bar {
    transition-duration: 1ms;
  }
}
</style>
