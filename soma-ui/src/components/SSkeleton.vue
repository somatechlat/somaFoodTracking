<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'

interface SSkeletonProps {
  /** CSS width; numbers are treated as px. Default: 100%. */
  width?: string | number
  /** CSS height; numbers are treated as px. Default: 16px. */
  height?: string | number
  /** Corner radius token. */
  radius?: 'sm' | 'md' | 'full'
  /** Announce "Loading…" to assistive tech (off by default: placeholders are decorative). */
  announce?: boolean
  /** Custom announcement text when `announce` is on. */
  label?: string
}

const props = withDefaults(defineProps<SSkeletonProps>(), {
  width: undefined,
  height: undefined,
  radius: 'sm',
  announce: false,
  label: undefined,
})

const { t } = useSomaI18n()

const RADIUS: Record<'sm' | 'md' | 'full', string> = {
  sm: 'var(--sft-radius-inner)',
  md: 'var(--sft-radius-input)',
  full: 'var(--sft-radius-full)',
}

function normalize(value: string | number | undefined, fallback: string): string {
  if (value === undefined) return fallback
  return typeof value === 'number' ? `${value}px` : value
}

const style = computed(() => ({
  width: normalize(props.width, '100%'),
  height: normalize(props.height, '16px'),
  borderRadius: RADIUS[props.radius],
}))
</script>

<template>
  <div
    class="s-skeleton"
    :style="style"
    :role="props.announce ? 'status' : undefined"
    :aria-hidden="props.announce ? undefined : 'true'"
  >
    <span v-if="props.announce" class="sr-only">{{ props.label ?? t('loading') }}</span>
  </div>
</template>

<style scoped>
.s-skeleton {
  position: relative;
  overflow: hidden;
  background: var(--sft-field-bg);
  flex-shrink: 0;
}

.s-skeleton::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, transparent, var(--sft-skeleton-shine), transparent);
  transform: translateX(-100%);
  animation: s-skeleton-shimmer 1.4s var(--sft-ease) infinite;
}

@keyframes s-skeleton-shimmer {
  to {
    transform: translateX(100%);
  }
}

@media (prefers-reduced-motion: reduce) {
  .s-skeleton::after {
    animation: none;
    background: none;
  }
}
</style>
