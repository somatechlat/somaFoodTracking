<script setup lang="ts">
import { computed, useId, useSlots } from 'vue'

interface SCardProps {
  title?: string
  subtitle?: string
  footer?: string
  /** Mono micro label rendered in the card's label row. */
  label?: string
  /** Surface recipe: light data card (default) or the panel variant. */
  variant?: 'data' | 'panel'
  /** Featured card: brand border + brand-glow shadow (SFT-38 §2.2). */
  featured?: boolean
  /** Signature card-brand hover: the card fills brand orange. */
  brandHover?: boolean
  /** Renders the card as a link with a fading affordance arrow. */
  href?: string
}

const props = withDefaults(defineProps<SCardProps>(), {
  title: undefined,
  subtitle: undefined,
  footer: undefined,
  label: undefined,
  variant: 'data',
  featured: false,
  brandHover: false,
  href: undefined,
})

const titleId = useId()
const slots = useSlots()
const hasHeader = computed(() => Boolean(props.title || props.subtitle))
const hasLabelRow = computed(
  () => Boolean(props.label || props.href) || Boolean(slots.label || slots.chip),
)
const isLink = computed(() => Boolean(props.href))
</script>

<template>
  <component
    :is="isLink ? 'a' : 'section'"
    :href="props.href"
    class="s-card"
    :class="[
      `s-card--${props.variant}`,
      {
        'has-header': hasHeader || $slots.header,
        'has-label-row': hasLabelRow,
        's-card--featured': props.featured,
        's-card--brand-hover': props.brandHover,
      },
    ]"
    :aria-labelledby="props.title ? titleId : undefined"
  >
    <!-- Label row (SFT-38 §2.1): mono label + chip + corner affordance. -->
    <div v-if="hasLabelRow" class="s-card__label-row">
      <p class="s-card__label s-mono-label">
        <slot name="label">{{ props.label }}</slot>
      </p>
      <span v-if="$slots.chip" class="s-card__chip"><slot name="chip" /></span>
      <span class="s-card__affordance" :class="{ 'is-fading': props.brandHover }">
        <slot name="affordance">
          <svg class="s-card__arrow" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
            <path
              d="M4.5 11.5 11.5 4.5M6 4.5h5.5V10"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </slot>
      </span>
    </div>

    <header v-if="hasHeader || $slots.header" class="s-card__header">
      <slot name="header">
        <h2 v-if="props.title" :id="titleId" class="s-card__title">{{ props.title }}</h2>
        <p v-if="props.subtitle" class="s-card__subtitle">{{ props.subtitle }}</p>
      </slot>
    </header>
    <div class="s-card__body">
      <slot />
    </div>
    <footer v-if="props.footer || $slots.footer" class="s-card__footer">
      <slot name="footer">{{ props.footer }}</slot>
    </footer>
  </component>
</template>

<style scoped>
/*
 * §2.1 data card + §2.2 brand signatures. The card is a content-context
 * scope (see tokens.css): nested components read `--sft-*` text/border
 * tokens that are already correct for a light card in either theme.
 */
.s-card {
  display: flex;
  flex-direction: column;
  background: var(--sft-card);
  color: var(--sft-text);
  border: 1px solid var(--sft-card-border);
  border-radius: var(--sft-radius-card);
  box-shadow: var(--sft-shadow-card);
  text-decoration: none;
  transition:
    transform var(--sft-duration-base) var(--sft-ease),
    box-shadow var(--sft-duration-base) var(--sft-ease),
    background-color var(--sft-duration-fade) ease,
    border-color var(--sft-duration-base) var(--sft-ease),
    color var(--sft-duration-fade) ease;
}

/* Restrained hover-lift: 1px only. */
.s-card:hover {
  transform: translateY(-1px);
  box-shadow: var(--sft-shadow-md);
}

@media (prefers-reduced-motion: reduce) {
  .s-card:hover {
    transform: none;
  }
}

/* Panel variant: dark card in dark theme, warm gray in light theme. */
.s-card--panel {
  background: var(--sft-panel);
  border-color: var(--sft-border);
}

/* Featured card (§2.2): brand border + brand-glow shadow. */
.s-card--featured {
  border-color: var(--sft-accent);
  box-shadow: var(--sft-shadow-glow);
}

.s-card--featured:hover {
  box-shadow: var(--sft-shadow-glow);
}

/*
 * Signature card-brand hover (§2.2): the card fills brand orange, all inner
 * text turns white and the corner arrow fades in 0 -> 1 over 0.3s. The
 * content-context tokens are re-pointed at a brand bundle so nested
 * components (badges, inputs, buttons) flip together with the card.
 */
.s-card--brand-hover:hover,
.s-card--brand-hover:focus-visible {
  background-color: var(--sft-accent);
  border-color: var(--sft-accent);
  color: var(--sft-ctx-brand-text);
  --sft-text: var(--sft-ctx-brand-text);
  --sft-text-muted: var(--sft-ctx-brand-muted);
  --sft-text-subtle: var(--sft-ctx-brand-subtle);
  --sft-text-inverse: var(--sft-ctx-brand-inverse);
  --sft-border: var(--sft-ctx-brand-border);
  --sft-border-strong: var(--sft-ctx-brand-border-strong);
  --sft-hover-tint: var(--sft-ctx-brand-hover-tint);
  --sft-card: var(--sft-accent);
  --sft-card-border: var(--sft-ctx-brand-border);
}

@media (prefers-reduced-motion: reduce) {
  .s-card,
  .s-card--brand-hover:hover {
    transition-duration: 1ms;
  }
}

/* Label row ---------------------------------------------------------------- */
.s-card__label-row {
  display: flex;
  align-items: center;
  gap: var(--sft-space-3);
  padding: var(--sft-space-5) var(--sft-space-5) 0;
}

.s-card__label {
  flex: 1 1 auto;
  min-width: 0;
}

.s-card__chip {
  display: inline-flex;
  align-items: center;
  flex: none;
}

.s-card__affordance {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 28px;
  height: 28px;
  border-radius: var(--sft-radius-pill);
  border: 1px solid var(--sft-border);
  color: var(--sft-text-muted);
}

.s-card__arrow {
  width: 14px;
  height: 14px;
}

/* Signature arrow fade-in (0 -> 1, 0.3s ease). */
.s-card__affordance.is-fading {
  opacity: 0;
  transition: opacity var(--sft-duration-fade) ease;
}

.s-card--brand-hover:hover .s-card__affordance.is-fading,
.s-card--brand-hover:focus-visible .s-card__affordance.is-fading {
  opacity: 1;
}

@media (prefers-reduced-motion: reduce) {
  .s-card__affordance.is-fading {
    transition-duration: 1ms;
  }
}

.has-label-row .s-card__header {
  padding-top: var(--sft-space-3);
}

/* Header / body / footer --------------------------------------------------- */
.s-card__header {
  padding: var(--sft-space-5) var(--sft-space-5) 0;
}

.s-card__title {
  margin: 0;
  font-family: var(--sft-font-display);
  font-size: var(--sft-font-size-lg);
  font-weight: var(--sft-weight-semibold);
  letter-spacing: var(--sft-tracking-display);
  line-height: var(--sft-leading-tight);
  color: var(--sft-text);
}

.s-card__subtitle {
  margin: var(--sft-space-1) 0 0;
  font-family: var(--sft-font-sans);
  font-size: var(--sft-font-size-sm);
  line-height: var(--sft-leading-normal);
  color: var(--sft-text-muted);
}

.s-card__body {
  padding: var(--sft-space-5);
}

.has-header .s-card__body {
  padding-top: var(--sft-space-3);
}

.has-label-row .s-card__body {
  padding-top: var(--sft-space-3);
}

.s-card__footer {
  padding: var(--sft-space-4) var(--sft-space-5);
  border-top: 1px solid var(--sft-border);
}
</style>
