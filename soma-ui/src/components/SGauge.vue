<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'

interface SGaugeProps {
  value: number
  max?: number
  /** Accessible label; defaults to the translated `chartGauge` summary. */
  label?: string
  size?: number
}

const props = withDefaults(defineProps<SGaugeProps>(), {
  max: 100,
  label: undefined,
  size: 160,
})

const { t } = useSomaI18n()

const STROKE = 12

const clamped = computed(() => {
  // A non-positive maximum has no scale to read against: report 0 rather
  // than inventing one, so `aria-valuenow` never exceeds `aria-valuemax`.
  const max = props.max > 0 ? props.max : 0
  const value = Number.isFinite(props.value) ? props.value : 0
  return Math.min(Math.max(value, 0), max)
})

/** Progress in [0, 1]; a zero (or negative) maximum yields an empty gauge. */
const fraction = computed(() => (props.max > 0 ? clamped.value / props.max : 0))

const radius = computed(() => props.size / 2 - STROKE / 2 - 2)

/** Semicircle sweep: left (PI) to right (0). */
const arcPath = computed(() => {
  const cx = props.size / 2
  const cy = props.size / 2
  const r = radius.value
  return `M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`
})

/** Marker sits on the arc at angle theta = PI * (1 - fraction). */
const marker = computed(() => {
  const cx = props.size / 2
  const cy = props.size / 2
  const r = radius.value
  const theta = Math.PI * (1 - fraction.value)
  return { x: cx + r * Math.cos(theta), y: cy - r * Math.sin(theta) }
})

const meterAttrs = computed<Record<string, unknown>>(() => ({
  'aria-label': props.label ?? t('chartGauge', { value: props.value, max: props.max }),
}))

const dashOffset = computed(() => `${1 - fraction.value} 1`)
</script>

<template>
  <div
    class="s-gauge"
    role="meter"
    v-bind="meterAttrs"
    :aria-valuenow="clamped"
    :aria-valuemin="0"
    :aria-valuemax="props.max"
    :style="{ width: `${props.size}px` }"
  >
    <svg
      class="s-gauge__svg"
      :width="props.size"
      :height="props.size / 2 + STROKE"
      :viewBox="`0 0 ${props.size} ${props.size / 2 + STROKE}`"
      aria-hidden="true"
      focusable="false"
    >
      <path
        :d="arcPath"
        fill="none"
        stroke="var(--sft-viz-track)"
        :stroke-width="STROKE"
        stroke-linecap="round"
        pathLength="1"
      />
      <path
        class="s-gauge__progress"
        :d="arcPath"
        fill="none"
        stroke="var(--sft-accent)"
        :stroke-width="STROKE"
        stroke-linecap="round"
        pathLength="1"
        stroke-dasharray="1"
        :stroke-dashoffset="dashOffset"
      />
      <circle class="s-gauge__marker" :cx="marker.x" :cy="marker.y" r="5" />
    </svg>

    <p class="s-gauge__value">
      <span class="s-display-number s-gauge__number">{{ clamped }}</span>
      <span class="s-display-unit">{{ `/${props.max}` }}</span>
    </p>
  </div>
</template>

<style scoped>
.s-gauge {
  position: relative;
  display: inline-block;
  font-family: var(--sft-font-sans);
}

.s-gauge__svg {
  display: block;
}

.s-gauge__progress {
  transition: stroke-dashoffset var(--sft-duration-slow) var(--sft-ease);
}

.s-gauge__marker {
  fill: var(--sft-accent);
  stroke: var(--sft-card);
  stroke-width: 2;
}

.s-gauge__value {
  display: flex;
  align-items: baseline;
  justify-content: center;
  margin: calc(-1 * var(--sft-space-3)) 0 0;
}

.s-gauge__number {
  font-size: var(--sft-font-size-display-sm);
}

@media (prefers-reduced-motion: reduce) {
  .s-gauge__progress {
    transition-duration: 1ms;
  }
}
</style>
