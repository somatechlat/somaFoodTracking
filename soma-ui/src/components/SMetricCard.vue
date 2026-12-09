<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'
import SBadge from './SBadge.vue'
import SCard from './SCard.vue'
import type { SMetricStat, STone } from '../types'

interface SMetricCardProps {
  /** Mono micro label above the value. */
  label: string
  /** Display numeral (already formatted by the caller). */
  value: string
  /** Inline unit suffix shown after the value. */
  unit?: string
  /** Tone chip rendered in the label row. */
  chip?: string
  chipTone?: STone
  /** Small comparison figures under the headline value. */
  stats?: SMetricStat[]
  /** Makes the corner affordance a link to the metric's detail view. */
  href?: string
  /** Featured card: brand border + brand-glow shadow. */
  featured?: boolean
}

const props = withDefaults(defineProps<SMetricCardProps>(), {
  unit: undefined,
  chip: undefined,
  chipTone: 'neutral',
  stats: () => [],
  href: undefined,
  featured: false,
})

const { t } = useSomaI18n()

/**
 * The corner affordance is a real link only when a destination exists; its
 * accessible name comes from the shipped catalog.
 */
const affordanceAttrs = computed<Record<string, unknown>>(() => ({
  'aria-label': t('metricAffordance'),
}))
</script>

<template>
  <SCard
    class="s-metric-card"
    :label="props.label"
    :featured="props.featured"
    :brand-hover="Boolean(props.href)"
  >
    <template v-if="props.chip" #chip>
      <SBadge :tone="props.chipTone">{{ props.chip }}</SBadge>
    </template>

    <template #affordance>
      <a v-if="props.href" class="s-metric-card__affordance" :href="props.href" v-bind="affordanceAttrs">
        <svg class="s-metric-card__arrow" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
          <path
            d="M4.5 11.5 11.5 4.5M6 4.5h5.5V10"
            fill="none"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </a>
    </template>

    <div class="s-metric-card__value">
      <span class="s-display-number">{{ props.value }}</span>
      <span v-if="props.unit" class="s-display-unit">{{ props.unit }}</span>
    </div>

    <dl v-if="props.stats.length > 0" class="s-metric-card__stats">
      <div v-for="(stat, index) in props.stats" :key="`${stat.label}-${index}`" class="s-metric-card__stat">
        <dt class="s-mono-label">{{ stat.label }}</dt>
        <dd class="s-metric-card__stat-value">
          <SBadge v-if="stat.tone" :tone="stat.tone">{{ stat.value }}</SBadge>
          <span v-else>{{ stat.value }}</span>
        </dd>
      </div>
    </dl>

    <slot />
  </SCard>
</template>

<style scoped>
.s-metric-card__value {
  display: flex;
  align-items: baseline;
  gap: var(--sft-space-1);
}

.s-metric-card__affordance {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-pill);
  color: var(--sft-text-muted);
  text-decoration: none;
  transition:
    border-color var(--sft-duration-fast) var(--sft-ease),
    color var(--sft-duration-fast) var(--sft-ease);
}

.s-metric-card__affordance:hover {
  border-color: var(--sft-accent);
  color: var(--sft-accent-text);
}

.s-metric-card__arrow {
  width: 14px;
  height: 14px;
}

.s-metric-card__stats {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sft-space-5);
  margin: var(--sft-space-4) 0 0;
}

.s-metric-card__stat {
  display: flex;
  flex-direction: column;
  gap: var(--sft-space-1);
  min-width: 0;
}

.s-metric-card__stat-value {
  display: flex;
  align-items: center;
  gap: var(--sft-space-2);
  margin: 0;
  font-family: var(--sft-font-display);
  font-size: var(--sft-font-size-lg);
  font-weight: var(--sft-weight-semibold);
  letter-spacing: var(--sft-tracking-display);
  font-variant-numeric: tabular-nums;
  color: var(--sft-text);
}
</style>
