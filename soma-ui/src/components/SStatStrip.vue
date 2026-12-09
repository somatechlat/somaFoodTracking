<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'
import type { SStatItem } from '../types'

interface SStatStripProps {
  stats: SStatItem[]
  /** Group label; defaults to the translated `statStripLabel` string. */
  label?: string
}

const props = withDefaults(defineProps<SStatStripProps>(), {
  label: undefined,
})

const { t } = useSomaI18n()

/** Group label always resolves through a translation catalog. */
const groupAttrs = computed<Record<string, unknown>>(() => ({
  'aria-label': props.label ?? t('statStripLabel'),
}))
</script>

<template>
  <dl class="s-stat-strip" v-bind="groupAttrs">
    <div v-for="(stat, index) in props.stats" :key="`${stat.label}-${index}`" class="s-stat-strip__item">
      <dt class="s-stat-strip__label">
        <span class="s-mono-label">{{ stat.label }}</span>
        <span v-if="stat.tone" class="s-stat-strip__dot" :class="`is-${stat.tone}`" aria-hidden="true"></span>
      </dt>
      <dd class="s-stat-strip__value">
        <span class="s-display-number s-stat-strip__number">{{ stat.value }}</span>
        <span v-if="stat.unit" class="s-display-unit">{{ stat.unit }}</span>
      </dd>
    </div>
  </dl>
</template>

<style scoped>
.s-stat-strip {
  display: flex;
  flex-wrap: wrap;
  align-items: stretch;
  margin: 0;
  padding: var(--sft-space-4) 0;
  border-top: 1px solid var(--sft-border);
  border-bottom: 1px solid var(--sft-border);
}

.s-stat-strip__item {
  display: flex;
  flex-direction: column;
  gap: var(--sft-space-2);
  padding: 0 var(--sft-space-5);
  border-left: 1px solid var(--sft-border);
}

/* Vertical dividers between groups (§2.1 stat strip). */
.s-stat-strip__item:first-child {
  padding-left: 0;
  border-left: none;
}

.s-stat-strip__label {
  display: flex;
  align-items: center;
  gap: var(--sft-space-2);
  margin: 0;
}

.s-stat-strip__dot {
  width: 6px;
  height: 6px;
  flex: none;
  border-radius: var(--sft-radius-full);
  background: var(--sft-text-subtle);
}

.s-stat-strip__dot.is-ok {
  background: var(--sft-ok);
}

.s-stat-strip__dot.is-warn {
  background: var(--sft-warn);
}

.s-stat-strip__dot.is-danger {
  background: var(--sft-danger);
}

.s-stat-strip__dot.is-neutral {
  background: var(--sft-text-subtle);
}

.s-stat-strip__value {
  display: flex;
  align-items: baseline;
  margin: 0;
}

.s-stat-strip__number {
  font-size: var(--sft-font-size-display-sm);
}
</style>
