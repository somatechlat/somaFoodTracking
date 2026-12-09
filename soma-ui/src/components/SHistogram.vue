<script setup lang="ts">
import { computed, useId } from 'vue'
import { useSomaI18n } from '../i18n'

interface SHistogramProps {
  /** Bar heights; each value becomes one bar, scaled to the tallest bar. */
  values: number[]
  width?: number
  height?: number
  /** Indices of the bars highlighted in brand orange. */
  highlight?: number[]
  /** Accessible label; defaults to the translated `chartDistribution` summary. */
  label?: string
}

const props = withDefaults(defineProps<SHistogramProps>(), {
  width: 160,
  height: 40,
  highlight: () => [],
  label: undefined,
})

const { t } = useSomaI18n()
const clipId = `${useId()}-hist-clip`

const PAD = 2
const GAP = 2

const finiteValues = computed(() => props.values.filter((value) => Number.isFinite(value) && value >= 0))
const maxValue = computed(() =>
  finiteValues.value.length === 0 ? 0 : Math.max(...finiteValues.value),
)

const bars = computed(() => {
  const count = props.values.length
  if (count === 0) return []
  const width = (props.width - 2 * PAD - GAP * (count - 1)) / count
  const innerHeight = props.height - 2 * PAD
  return props.values.map((value, index) => {
    const safe = Number.isFinite(value) && value >= 0 ? value : 0
    const ratio = maxValue.value === 0 ? 0 : safe / maxValue.value
    const barHeight = ratio * innerHeight
    return {
      index,
      x: PAD + index * (width + GAP),
      width,
      y: PAD + innerHeight - barHeight,
      height: barHeight,
      highlighted: props.highlight.includes(index),
    }
  })
})

const chartAttrs = computed<Record<string, unknown>>(() => {
  const summary =
    props.values.length === 0
      ? t('chartEmpty')
      : t('chartDistribution', {
          count: props.values.length,
          peak: maxValue.value,
        })
  return { 'aria-label': props.label ?? summary }
})
</script>

<template>
  <svg
    class="s-histogram"
    :class="{ 'is-empty': bars.length === 0 }"
    :width="props.width"
    :height="props.height"
    :viewBox="`0 0 ${props.width} ${props.height}`"
    role="img"
    v-bind="chartAttrs"
  >
    <!-- Real math only: bar heights are value / max, rounded at the top. -->
    <defs>
      <clipPath :id="clipId">
        <rect x="0" y="0" :width="props.width" :height="props.height" />
      </clipPath>
    </defs>

    <line
      :x1="PAD"
      :y1="props.height - PAD"
      :x2="props.width - PAD"
      :y2="props.height - PAD"
      stroke="var(--sft-viz-track)"
      stroke-width="1"
      stroke-linecap="round"
    />

    <g :clip-path="`url(#${clipId})`">
      <rect
        v-for="bar in bars"
        :key="bar.index"
        class="s-histogram__bar"
        :class="{ 'is-highlighted': bar.highlighted }"
        :x="bar.x"
        :y="bar.y"
        :width="bar.width"
        :height="bar.height"
        rx="2"
      />
    </g>
  </svg>
</template>

<style scoped>
.s-histogram {
  display: block;
  overflow: visible;
}

.s-histogram__bar {
  fill: var(--sft-viz-bar);
}

.s-histogram__bar.is-highlighted {
  fill: var(--sft-accent);
}

.s-histogram.is-empty {
  opacity: 0.7;
}
</style>
