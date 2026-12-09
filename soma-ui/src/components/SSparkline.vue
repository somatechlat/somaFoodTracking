<script setup lang="ts">
import { computed, useId } from 'vue'
import { useSomaI18n } from '../i18n'

interface SSparklineProps {
  /** Real data points; the line is normalized over their own min/max. */
  values: number[]
  width?: number
  height?: number
  /** Accessible label; defaults to the translated `chartTrend` summary. */
  label?: string
  /** Fill the area under the line with the brand gradient. */
  area?: boolean
}

const props = withDefaults(defineProps<SSparklineProps>(), {
  width: 160,
  height: 40,
  label: undefined,
  area: true,
})

const { t } = useSomaI18n()
const gradientId = `${useId()}-spark-fill`

const PAD = 2

const bounds = computed(() => {
  const values = props.values
  let min = Number.POSITIVE_INFINITY
  let max = Number.NEGATIVE_INFINITY
  for (const value of values) {
    if (!Number.isFinite(value)) continue
    if (value < min) min = value
    if (value > max) max = value
  }
  if (!Number.isFinite(min) || !Number.isFinite(max)) return null
  return { min, max }
})

const finiteValues = computed(() => props.values.filter((value) => Number.isFinite(value)))

/** A trend needs at least two points; below that nothing is drawn. */
const drawable = computed(() => finiteValues.value.length >= 2 && bounds.value !== null)

const points = computed(() => {
  const b = bounds.value
  if (!b) return []
  const n = finiteValues.value.length
  const span = b.max - b.min
  const innerWidth = props.width - 2 * PAD
  const innerHeight = props.height - 2 * PAD
  return finiteValues.value.map((value, index) => {
    const x = PAD + (n === 1 ? innerWidth / 2 : (index * innerWidth) / (n - 1))
    // A flat series is drawn as a centered line rather than dividing by zero.
    const ratio = span === 0 ? 0.5 : (value - b.min) / span
    const y = PAD + innerHeight - ratio * innerHeight
    return { x, y }
  })
})

const linePath = computed(() =>
  points.value.map((p, index) => `${index === 0 ? 'M' : 'L'}${p.x} ${p.y}`).join(' '),
)

const areaPath = computed(() => {
  const first = points.value[0]
  const last = points.value[points.value.length - 1]
  if (!first || !last) return ''
  return `${linePath.value} L${last.x} ${props.height} L${first.x} ${props.height} Z`
})

const chartAttrs = computed<Record<string, unknown>>(() => {
  const b = bounds.value
  const summary =
    b === null || finiteValues.value.length < 2
      ? t('chartNotEnoughData')
      : t('chartTrend', {
          count: finiteValues.value.length,
          min: b.min,
          max: b.max,
        })
  return { 'aria-label': props.label ?? summary }
})
</script>

<template>
  <svg
    class="s-sparkline"
    :class="{ 'is-empty': !drawable }"
    :width="props.width"
    :height="props.height"
    :viewBox="`0 0 ${props.width} ${props.height}`"
    role="img"
    v-bind="chartAttrs"
  >
    <defs>
      <linearGradient :id="gradientId" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="var(--sft-accent)" stop-opacity="0.32" />
        <stop offset="100%" stop-color="var(--sft-accent)" stop-opacity="0" />
      </linearGradient>
    </defs>

    <!-- Real math only: the polyline is the caller's data, normalized to its
         own min/max. Fewer than two points draw nothing. -->
    <template v-if="drawable">
      <path v-if="props.area" :d="areaPath" :fill="`url(#${gradientId})`" stroke="none" />
      <path
        :d="linePath"
        fill="none"
        stroke="var(--sft-accent)"
        stroke-width="1.6"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    </template>

    <!-- Honest empty state: a flat track, never a made-up trend. -->
    <line
      v-else
      :x1="PAD"
      :y1="height / 2"
      :x2="width - PAD"
      :y2="height / 2"
      stroke="var(--sft-viz-track)"
      stroke-width="1.6"
      stroke-dasharray="3 3"
      stroke-linecap="round"
    />
  </svg>
</template>

<style scoped>
.s-sparkline {
  display: block;
  overflow: visible;
}

.s-sparkline.is-empty {
  opacity: 0.7;
}
</style>
