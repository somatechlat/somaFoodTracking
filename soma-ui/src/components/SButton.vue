<script setup lang="ts">
interface SButtonProps {
  variant?: 'primary' | 'cta' | 'secondary' | 'ghost' | 'danger'
  size?: 'sm' | 'md'
  type?: 'button' | 'submit' | 'reset'
  loading?: boolean
  disabled?: boolean
}

const props = withDefaults(defineProps<SButtonProps>(), {
  variant: 'primary',
  size: 'md',
  type: 'button',
  loading: false,
  disabled: false,
})
</script>

<template>
  <button
    :type="props.type"
    class="s-button s-focus-ring"
    :class="[
      `s-button--${props.variant}`,
      `s-button--${props.size}`,
      { 'is-loading': props.loading },
    ]"
    :disabled="props.disabled || props.loading"
    :aria-busy="props.loading ? 'true' : undefined"
  >
    <span v-if="props.loading" class="s-button__spinner" aria-hidden="true"></span>
    <span v-else-if="$slots.icon" class="s-button__icon" aria-hidden="true">
      <slot name="icon" />
    </span>
    <span v-if="$slots.default" class="s-button__label">
      <slot />
    </span>
  </button>
</template>

<style scoped>
/*
 * §2.2: pills/CTAs are rounded-full, uppercase, font-black, tracked out.
 * The primary CTA carries the brand gradient and performs the signature
 * CTA inversion on hover (brand pill -> ink pill, ink text -> white).
 */
.s-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--sft-space-2);
  border: 1px solid transparent;
  border-radius: var(--sft-radius-pill);
  font-family: var(--sft-font-sans);
  font-size: var(--sft-font-size-micro);
  font-weight: var(--sft-weight-black);
  letter-spacing: var(--sft-tracking-pill);
  text-transform: uppercase;
  line-height: var(--sft-leading-tight);
  cursor: pointer;
  white-space: nowrap;
  transition:
    background-color var(--sft-duration-base) var(--sft-ease),
    background-image var(--sft-duration-base) var(--sft-ease),
    border-color var(--sft-duration-base) var(--sft-ease),
    color var(--sft-duration-base) var(--sft-ease),
    box-shadow var(--sft-duration-base) var(--sft-ease),
    transform var(--sft-duration-fast) var(--sft-ease);
}

.s-button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.s-button:not(:disabled):active {
  transform: translateY(1px);
}

/* Sizes */
.s-button--sm {
  padding: var(--sft-space-2) var(--sft-space-3);
  font-size: var(--sft-font-size-micro-sm);
  letter-spacing: var(--sft-tracking-pill);
  min-height: 28px;
}

.s-button--md {
  padding: var(--sft-space-3) var(--sft-space-5);
  min-height: 40px;
}

/* Variants */
.s-button--primary,
.s-button--cta {
  background: var(--sft-accent-gradient);
  color: var(--sft-accent-fg);
  box-shadow: var(--sft-shadow-glow);
}

/* Signature CTA inversion (§2.2): brand pill turns ink, text turns white. */
.s-button--primary:hover:not(:disabled),
.s-button--cta:hover:not(:disabled) {
  background: var(--sft-ink);
  background-image: none;
  color: var(--sft-accent-fg);
}

.s-button--primary:active:not(:disabled),
.s-button--cta:active:not(:disabled) {
  background: var(--sft-ink);
  background-image: none;
}

/*
 * Hero-band CTA (§2.2): the primary recipe at display scale. Size classes
 * stay accepted but the hero recipe sets the scale.
 */
.s-button--cta {
  padding: var(--sft-space-4) var(--sft-space-7);
  min-height: 56px;
  font-size: var(--sft-font-size-sm);
  letter-spacing: var(--sft-tracking-pill);
}

.s-button--secondary {
  background: transparent;
  border-color: var(--sft-border-strong);
  color: var(--sft-text);
}

.s-button--secondary:hover:not(:disabled) {
  border-color: var(--sft-accent);
  color: var(--sft-accent);
}

.s-button--ghost {
  background: transparent;
  border-color: transparent;
  color: var(--sft-text-muted);
}

.s-button--ghost:hover:not(:disabled) {
  background: var(--sft-hover-tint);
  color: var(--sft-text);
}

.s-button--danger {
  background: var(--sft-danger);
  color: var(--sft-accent-fg);
}

.s-button--danger:hover:not(:disabled) {
  background: var(--sft-ink);
  background-image: none;
  color: var(--sft-accent-fg);
}

/* Icon + label */
.s-button__icon {
  display: inline-flex;
  align-items: center;
  font-size: 1.1em;
}

.s-button__spinner {
  width: 0.9em;
  height: 0.9em;
  border-radius: var(--sft-radius-full);
  border: 2px solid currentColor;
  border-top-color: transparent;
  animation: s-button-spin 0.7s linear infinite;
}

@keyframes s-button-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .s-button,
  .s-button:not(:disabled):active {
    transition-duration: 1ms;
    transform: none;
  }

  .s-button__spinner {
    animation-duration: 2s;
  }
}
</style>
