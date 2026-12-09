<script setup lang="ts">
import type { STone } from '../types'

interface SBadgeProps {
  tone?: STone
  /** Hide the leading status dot (decorative by default). */
  dot?: boolean
}

const props = withDefaults(defineProps<SBadgeProps>(), {
  tone: 'neutral',
  dot: true,
})
</script>

<template>
  <span class="s-badge" :class="`s-badge--${props.tone}`">
    <span v-if="props.dot" class="s-badge__dot" aria-hidden="true"></span>
    <span class="s-badge__text"><slot /></span>
  </span>
</template>

<style scoped>
/*
 * §2.1/§2.2: tinted pill, leading status dot, mono caps label. Tone text
 * colors come from the content-context bundle so badges read correctly on
 * dark chrome and on light cards alike.
 */
.s-badge {
  display: inline-flex;
  align-items: center;
  gap: var(--sft-space-1);
  padding: 2px var(--sft-space-2);
  border: 1px solid transparent;
  border-radius: var(--sft-radius-pill);
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro-sm);
  font-weight: var(--sft-weight-medium);
  letter-spacing: var(--sft-tracking-micro);
  line-height: var(--sft-leading-tight);
  text-transform: uppercase;
  white-space: nowrap;
}

.s-badge__dot {
  width: 6px;
  height: 6px;
  flex: none;
  border-radius: var(--sft-radius-full);
  background: currentColor;
}

.s-badge--ok {
  background: var(--sft-ok-surface);
  border-color: color-mix(in srgb, var(--sft-ok) 35%, transparent);
  color: var(--sft-ok-text);
}

.s-badge--warn {
  background: var(--sft-warn-surface);
  border-color: color-mix(in srgb, var(--sft-warn) 35%, transparent);
  color: var(--sft-warn-text);
}

.s-badge--danger {
  background: var(--sft-danger-surface);
  border-color: color-mix(in srgb, var(--sft-danger) 35%, transparent);
  color: var(--sft-danger-text);
}

.s-badge--neutral {
  background: var(--sft-hover-tint);
  border-color: var(--sft-border);
  color: var(--sft-text-muted);
}
</style>
