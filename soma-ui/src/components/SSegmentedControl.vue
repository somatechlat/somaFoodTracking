<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'
import type { SSegment } from '../types'

interface SSegmentedControlProps {
  options: SSegment[]
  /** Selected option value (controlled). */
  modelValue: string
  /** Group label; defaults to the translated `optionsGroup` string. */
  label?: string
  disabled?: boolean
}

const props = withDefaults(defineProps<SSegmentedControlProps>(), {
  label: undefined,
  disabled: false,
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const { t } = useSomaI18n()

const selectedIndex = computed(() => {
  const index = props.options.findIndex((option) => option.value === props.modelValue)
  return index < 0 ? 0 : index
})

/** Group label always resolves through a translation catalog. */
const groupAttrs = computed<Record<string, unknown>>(() => ({
  'aria-label': props.label ?? t('optionsGroup'),
}))

function select(option: SSegment): void {
  if (props.disabled || option.disabled) return
  emit('update:modelValue', option.value)
}

function onKeydown(event: KeyboardEvent): void {
  const forward = event.key === 'ArrowRight' || event.key === 'ArrowDown'
  const backward = event.key === 'ArrowLeft' || event.key === 'ArrowUp'
  if (!forward && !backward) return
  event.preventDefault()
  const count = props.options.length
  if (count === 0) return
  const step = forward ? 1 : count - 1
  for (let offset = 1; offset <= count; offset += 1) {
    const index = (selectedIndex.value + step * offset) % count
    const candidate = props.options[index]
    if (candidate && !candidate.disabled) {
      select(candidate)
      return
    }
  }
}

const pillStyle = computed(() => ({
  '--sft-segment-count': String(Math.max(props.options.length, 1)),
  '--sft-active-index': String(selectedIndex.value),
}))
</script>

<template>
  <div
    class="s-segmented"
    role="radiogroup"
    v-bind="groupAttrs"
    :style="pillStyle"
    :class="{ 'is-disabled': props.disabled }"
    @keydown="onKeydown"
  >
    <span class="s-segmented__pill" aria-hidden="true"></span>
    <button
      v-for="option in props.options"
      :key="option.value"
      type="button"
      class="s-segmented__option"
      :class="{ 'is-active': option.value === props.modelValue }"
      role="radio"
      :aria-checked="option.value === props.modelValue ? 'true' : 'false'"
      :tabindex="option.value === props.modelValue ? 0 : -1"
      :disabled="props.disabled || option.disabled"
      @click="select(option)"
    >
      <span v-if="$slots.icon" class="s-segmented__icon" aria-hidden="true">
        <slot name="icon" :option="option" :active="option.value === props.modelValue" />
      </span>
      <span v-if="option.tone" class="s-segmented__dot" :class="`is-${option.tone}`" aria-hidden="true"></span>
      <span class="s-segmented__text">{{ option.label }}</span>
    </button>
  </div>
</template>

<style scoped>
.s-segmented {
  position: relative;
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: 1fr;
  padding: var(--sft-space-1);
  background: var(--sft-field-bg);
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-pill);
  /* Sliding-pill geometry, written inline by the component. */
  --sft-segment-count: 1;
  --sft-active-index: 0;
}

/* Sliding active pill (§2.1): transform only, no DOM measurement. */
.s-segmented__pill {
  position: absolute;
  top: var(--sft-space-1);
  bottom: var(--sft-space-1);
  left: var(--sft-space-1);
  width: calc((100% - 2 * var(--sft-space-1)) / var(--sft-segment-count, 1));
  border-radius: var(--sft-radius-pill);
  background: var(--sft-accent-gradient);
  box-shadow: var(--sft-shadow-raised);
  transform: translateX(calc(var(--sft-active-index, 0) * 100%));
  transition: transform var(--sft-duration-base) var(--sft-ease);
  pointer-events: none;
}

.s-segmented__option {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--sft-space-2);
  padding: var(--sft-space-2) var(--sft-space-3);
  background: transparent;
  border: none;
  border-radius: var(--sft-radius-pill);
  color: var(--sft-text-muted);
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro-sm);
  font-weight: var(--sft-weight-medium);
  letter-spacing: var(--sft-tracking-micro);
  text-transform: uppercase;
  white-space: nowrap;
  cursor: pointer;
  transition: color var(--sft-duration-base) var(--sft-ease);
}

.s-segmented__option.is-active {
  color: var(--sft-accent-fg);
}

.s-segmented__option:focus-visible {
  outline: var(--sft-focus-ring-width) solid var(--sft-focus-ring-color);
  outline-offset: var(--sft-focus-ring-offset);
}

.s-segmented__option:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.s-segmented__dot {
  width: 6px;
  height: 6px;
  flex: none;
  border-radius: var(--sft-radius-full);
  background: var(--sft-text-muted);
}

.s-segmented__icon {
  display: inline-flex;
  align-items: center;
  flex: none;
}

.s-segmented__icon :deep(svg) {
  width: 14px;
  height: 14px;
}

.s-segmented__dot.is-ok {
  background: var(--sft-ok);
}

.s-segmented__dot.is-warn {
  background: var(--sft-warn);
}

.s-segmented__dot.is-danger {
  background: var(--sft-danger);
}

.s-segmented__dot.is-neutral {
  background: var(--sft-text-subtle);
}

@media (prefers-reduced-motion: reduce) {
  .s-segmented__pill {
    transition-duration: 1ms;
  }
}
</style>
