<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'
import type { SWizardStep } from '../types'

interface SWizardStepperProps {
  steps: SWizardStep[]
  /** Current step, 1-based (wizard stores count from 1). */
  current: number
  /** Nav landmark label; defaults to the translated `wizardSteps` string. */
  label?: string
}

const props = withDefaults(defineProps<SWizardStepperProps>(), {
  label: undefined,
})

const emit = defineEmits<{
  /** Emitted with the 1-based step number when a reachable step is chosen. */
  select: [step: number]
}>()

const { t } = useSomaI18n()

type StepState = 'complete' | 'current' | 'upcoming'

interface StepView {
  index: number
  step: SWizardStep
  /** Mono step number, zero-padded (`01`). */
  number: string
  state: StepState
  disabled: boolean
}

function stateAt(index: number): StepState {
  const position = index + 1
  if (position === props.current) return 'current'
  return position < props.current ? 'complete' : 'upcoming'
}

const steps = computed<StepView[]>(() =>
  props.steps.map((step, index) => {
    const state = stateAt(index)
    return {
      index,
      step,
      number: String(index + 1).padStart(2, '0'),
      state,
      // Default policy: steps ahead stay locked until reached; an explicit
      // `disabled` flag overrides it in either direction.
      disabled: step.disabled ?? state === 'upcoming',
    }
  }),
)

/** Nav landmark label always resolves through a translation catalog. */
const navAttrs = computed<Record<string, unknown>>(() => ({
  'aria-label': props.label ?? t('wizardSteps'),
}))

function statusText(state: StepState): string {
  if (state === 'complete') return t('stepComplete')
  return state === 'current' ? t('stepCurrent') : t('stepUpcoming')
}

function select(view: StepView): void {
  if (view.disabled) return
  emit('select', view.index + 1)
}
</script>

<template>
  <nav class="s-wizard-stepper" v-bind="navAttrs">
    <ol class="s-wizard-stepper__list">
      <li v-for="view in steps" :key="view.step.value" class="s-wizard-stepper__item">
        <button
          type="button"
          class="s-wizard-stepper__step"
          :class="{
            'is-current': view.state === 'current',
            'is-complete': view.state === 'complete',
          }"
          :aria-current="view.state === 'current' ? 'step' : undefined"
          :disabled="view.disabled"
          @click="select(view)"
        >
          <span class="s-wizard-stepper__badge" aria-hidden="true">
            <!-- Complete steps show the check; the rest show their number. -->
            <svg
              v-if="view.state === 'complete'"
              class="s-wizard-stepper__check"
              viewBox="0 0 16 16"
              focusable="false"
            >
              <path
                d="m4 8.4 2.6 2.6L12 5.2"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
            <span v-else class="s-wizard-stepper__number">{{ view.number }}</span>
          </span>
          <span class="s-wizard-stepper__title">{{ view.step.label }}</span>
          <span class="sr-only"> — {{ statusText(view.state) }}</span>
        </button>
      </li>
    </ol>
  </nav>
</template>

<style scoped>
.s-wizard-stepper {
  display: block;
}

.s-wizard-stepper__list {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sft-space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}

.s-wizard-stepper__step {
  display: inline-flex;
  align-items: center;
  gap: var(--sft-space-2);
  padding: var(--sft-space-2) var(--sft-space-3);
  background: transparent;
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-pill);
  color: var(--sft-text-muted);
  font-family: var(--sft-font-sans);
  font-size: var(--sft-font-size-sm);
  font-weight: var(--sft-weight-medium);
  cursor: pointer;
  transition:
    background-color var(--sft-duration-base) var(--sft-ease),
    background-image var(--sft-duration-base) var(--sft-ease),
    border-color var(--sft-duration-base) var(--sft-ease),
    color var(--sft-duration-base) var(--sft-ease);
}

.s-wizard-stepper__step:hover:not(:disabled) {
  border-color: var(--sft-border-strong);
  color: var(--sft-text);
}

.s-wizard-stepper__step:focus-visible {
  outline: var(--sft-focus-ring-width) solid var(--sft-focus-ring-color);
  outline-offset: var(--sft-focus-ring-offset);
}

.s-wizard-stepper__step:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

/* Complete steps: ink text and a brand check. */
.s-wizard-stepper__step.is-complete {
  color: var(--sft-text);
}

.s-wizard-stepper__step.is-complete .s-wizard-stepper__badge {
  border-color: var(--sft-accent);
  color: var(--sft-accent);
}

.s-wizard-stepper__step.is-complete .s-wizard-stepper__check {
  opacity: 1;
}

/* Current step: the brand pill (§2.2). */
.s-wizard-stepper__step.is-current {
  background: var(--sft-accent-gradient);
  border-color: var(--sft-accent);
  color: var(--sft-accent-fg);
}

.s-wizard-stepper__step.is-current .s-wizard-stepper__badge {
  border-color: var(--sft-accent-fg);
  color: var(--sft-accent-fg);
}

.s-wizard-stepper__badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 22px;
  height: 22px;
  border: 1px solid var(--sft-border-strong);
  border-radius: var(--sft-radius-full);
  transition:
    border-color var(--sft-duration-base) var(--sft-ease),
    color var(--sft-duration-base) var(--sft-ease);
}

.s-wizard-stepper__number {
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro-sm);
  font-variant-numeric: tabular-nums;
  letter-spacing: var(--sft-tracking-micro);
}

.s-wizard-stepper__check {
  width: 12px;
  height: 12px;
  opacity: 0;
}

.s-wizard-stepper__title {
  white-space: nowrap;
}

@media (prefers-reduced-motion: reduce) {
  .s-wizard-stepper__step,
  .s-wizard-stepper__badge {
    transition-duration: 1ms;
  }
}
</style>
