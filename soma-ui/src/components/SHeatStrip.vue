<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'

interface SHeatStripProps {
  /** Real values; each becomes one rounded-square cell. */
  values: number[]
  /** Cells per row; the strip wraps into a grid when set. */
  columns?: number
  /** Accessible label; defaults to the translated `chartActivity` summary. */
  label?: string
}

const props = withDefaults(defineProps<SHeatStripProps>(), {
  columns: undefined,
  label: undefined,
})

const { t } = useSomaI18n()

const finiteValues = computed(() => props.values.filter((value) => Number.isFinite(value) && value >= 0))
const maxValue = computed(() => (finiteValues.value.length === 0 ? 0 : Math.max(...finiteValues.value)))

/** First index carrying the peak value; that cell is drawn in brand orange. */
const peakIndex = computed(() => {
  if (maxValue.value === 0) return -1
  return props.values.findIndex((value) => value === maxValue.value)
})

const cells = computed(() =>
  props.values.map((value, index) => {
    const safe = Number.isFinite(value) && value >= 0 ? value : 0
    return {
      index,
      // Intensity is real normalized data, not decoration.
      intensity: maxValue.value === 0 ? 0 : safe / maxValue.value,
      peak: index === peakIndex.value,
    }
  }),
)

const gridStyle = computed(() =>
  props.columns ? { gridTemplateColumns: `repeat(${props.columns}, minmax(0, 1fr))` } : undefined,
)

const chartAttrs = computed<Record<string, unknown>>(() => {
  const summary =
    props.values.length === 0
      ? t('chartEmpty')
      : t('chartActivity', {
          count: props.values.length,
          min: finiteValues.value.length === 0 ? 0 : Math.min(...finiteValues.value),
          max: maxValue.value,
        })
  return { 'aria-label': props.label ?? summary }
})
</script>

<template>
  <div
    class="s-heat-strip"
    :class="{ 'is-empty': cells.length === 0 }"
    :style="gridStyle"
    role="img"
    v-bind="chartAttrs"
  >
    <!-- Real math only: cell intensity is value / max; the peak cell is brand. -->
    <span
      v-for="cell in cells"
      :key="cell.index"
      class="s-heat-strip__cell"
      :class="{ 'is-peak': cell.peak }"
      :style="{ '--sft-intensity': String(cell.intensity) }"
    ></span>
    <span v-if="cells.length === 0" class="s-heat-strip__track" aria-hidden="true"></span>
  </div>
</template>

<style scoped>
.s-heat-strip {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
  gap: var(--sft-space-1);
  /* Per-cell data intensity, written inline by the cell renderer. */
  --sft-intensity: 0;
}

.s-heat-strip__cell {
  aspect-ratio: 1;
  border-radius: var(--sft-radius-inner);
  background: var(--sft-viz-heat);
  opacity: calc(0.12 + 0.88 * var(--sft-intensity, 0));
}

/* Accent peak: the busiest cell in the strip. */
.s-heat-strip__cell.is-peak {
  background: var(--sft-accent);
  opacity: 1;
}

.s-heat-strip__track {
  grid-column: 1 / -1;
  height: 12px;
  border-radius: var(--sft-radius-inner);
  background: var(--sft-viz-track);
}

.s-heat-strip.is-empty {
  opacity: 0.7;
}
</style>
