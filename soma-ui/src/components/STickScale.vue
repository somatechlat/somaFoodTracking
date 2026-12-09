<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'

interface STickScaleProps {
  value: number
  min: number
  max: number
  /** Optimal band drawn in the middle of the scale. */
  optimal?: [number, number]
  /** Accessible label; defaults to the translated `chartScale` summary. */
  label?: string
}

const props = withDefaults(defineProps<STickScaleProps>(), {
  optimal: undefined,
  label: undefined,
})

const { t } = useSomaI18n()

const TICK_COUNT = 9

const span = computed(() => (props.max > props.min ? props.max - props.min : 0))

/** Value clamped into [min, max], as a percentage along the scale. */
const position = computed(() => {
  if (span.value === 0) return 0
  const clamped = Math.min(Math.max(props.value, props.min), props.max)
  return ((clamped - props.min) / span.value) * 100
})

const band = computed(() => {
  const range = props.optimal
  if (!range || span.value === 0) return null
  const [from, to] = range
  const lo = ((Math.min(from, to) - props.min) / span.value) * 100
  const hi = ((Math.max(from, to) - props.min) / span.value) * 100
  return {
    left: Math.min(Math.max(lo, 0), 100),
    width: Math.min(Math.max(hi - lo, 0), 100),
  }
})

const ticks = computed(() =>
  Array.from({ length: TICK_COUNT }, (_, index) => ({
    index,
    left: (index * 100) / (TICK_COUNT - 1),
    major: index === 0 || index === TICK_COUNT - 1 || index === (TICK_COUNT - 1) / 2,
  })),
)

const meterAttrs = computed<Record<string, unknown>>(() => ({
  'aria-label': props.label ?? t('chartScale', { min: props.min, max: props.max, value: props.value }),
}))
</script>

<template>
  <div
    class="s-tick-scale"
    role="meter"
    v-bind="meterAttrs"
    :aria-valuenow="props.value"
    :aria-valuemin="props.min"
    :aria-valuemax="props.max"
  >
    <div class="s-tick-scale__track">
      <span
        v-if="band"
        class="s-tick-scale__band"
        :style="{ left: `${band.left}%`, width: `${band.width}%` }"
      ></span>
      <span
        v-for="tick in ticks"
        :key="tick.index"
        class="s-tick-scale__tick"
        :class="{ 'is-major': tick.major }"
        :style="{ left: `${tick.left}%` }"
        aria-hidden="true"
      ></span>
      <span class="s-tick-scale__marker" :style="{ left: `${position}%` }" aria-hidden="true"></span>
    </div>

    <div class="s-tick-scale__labels" aria-hidden="true">
      <span class="s-mono-label">{{ t('tickLow') }}</span>
      <span v-if="props.optimal" class="s-mono-label">{{ t('tickOptimal') }}</span>
      <span class="s-mono-label">{{ t('tickHigh') }}</span>
    </div>
  </div>
</template>

<style scoped>
.s-tick-scale {
  display: flex;
  flex-direction: column;
  gap: var(--sft-space-2);
  width: 100%;
}

.s-tick-scale__track {
  position: relative;
  height: 24px;
  border-radius: var(--sft-radius-pill);
  background: var(--sft-viz-track);
}

.s-tick-scale__band {
  position: absolute;
  top: 0;
  bottom: 0;
  border-radius: var(--sft-radius-pill);
  background: color-mix(in srgb, var(--sft-ok) 22%, transparent);
}

.s-tick-scale__tick {
  position: absolute;
  top: 6px;
  width: 1px;
  height: 12px;
  background: var(--sft-viz-bar);
  transform: translateX(-50%);
}

.s-tick-scale__tick.is-major {
  top: 3px;
  height: 18px;
  background: var(--sft-viz-bar);
}

/* Accent marker: the current reading on the scale. */
.s-tick-scale__marker {
  position: absolute;
  top: -3px;
  width: 4px;
  height: 30px;
  border-radius: var(--sft-radius-pill);
  background: var(--sft-accent);
  box-shadow: var(--sft-shadow-raised);
  transform: translateX(-50%);
  transition: left var(--sft-duration-base) var(--sft-ease);
}

.s-tick-scale__labels {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--sft-space-2);
}

@media (prefers-reduced-motion: reduce) {
  .s-tick-scale__marker {
    transition-duration: 1ms;
  }
}
</style>
