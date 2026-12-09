<script setup lang="ts">
/**
 * CoreOverview — the SomaNetworkCore platform overview (SFT-38 §4).
 *
 * Inertia page fed by apps/networkcore/console_ui._overview_props: real counts
 * over Tenant / TenantModule QuerySets plus the derived pending-provisioning
 * set. Read-only: every write stays in the Django wizard (core_wizard).
 */
import { computed } from "vue";
import { SCard, STable, type STableColumn } from "soma-ui";
import { useI18n } from "vue-i18n";
import AppShell from "../shell/AppShell.vue";
import { formatNumber } from "../format";
import type { OverviewProps, PendingMissing, SharedProps } from "../types";

const props = defineProps<OverviewProps & SharedProps>();

const { t } = useI18n();

const inactiveCompanies = computed(() => props.companies.total - props.companies.active);

const usageColumns = computed<STableColumn[]>(() => [
  { key: "product", label: t("companies.table.modules"), sortable: true },
  { key: "count", label: t("overview.modules.active"), align: "right", sortable: true },
]);

function missingLabel(missing: PendingMissing[]): string {
  return missing.map((item) => t(`overview.pending.missing.${item}`)).join(", ");
}
</script>

<template>
  <AppShell :user="user" :locale="locale" active="overview">
    <header class="page-header">
      <h1 class="page-header__title">{{ t("overview.title") }}</h1>
      <p class="page-header__subtitle">{{ t("overview.subtitle") }}</p>
    </header>

    <div class="overview__cards">
      <SCard :title="t('overview.companies.title')">
        <dl class="stat-grid">
          <div class="stat">
            <dt>{{ t("overview.companies.total") }}</dt>
            <dd>{{ formatNumber(locale, companies.total) }}</dd>
          </div>
          <div class="stat">
            <dt>{{ t("overview.companies.active") }}</dt>
            <dd>{{ formatNumber(locale, companies.active) }}</dd>
          </div>
          <div class="stat">
            <dt>{{ t("overview.companies.inactive") }}</dt>
            <dd>{{ formatNumber(locale, inactiveCompanies) }}</dd>
          </div>
        </dl>
      </SCard>

      <SCard :title="t('overview.modules.title')">
        <dl class="stat-grid">
          <div class="stat">
            <dt>{{ t("overview.modules.active") }}</dt>
            <dd>{{ formatNumber(locale, moduleAssignments.active) }}</dd>
          </div>
          <div class="stat">
            <dt>{{ t("overview.modules.suspended") }}</dt>
            <dd>{{ formatNumber(locale, moduleAssignments.suspended) }}</dd>
          </div>
        </dl>
      </SCard>
    </div>

    <SCard :title="t('overview.modules.usageTitle')" class="overview__usage">
      <STable
        :columns="usageColumns"
        :rows="moduleUsage"
        row-key="key"
        :caption="t('overview.modules.usageTitle')"
      >
        <template #cell-count="{ value }">{{ formatNumber(locale, Number(value)) }}</template>
      </STable>
    </SCard>

    <SCard :title="t('overview.pending.title')" :subtitle="t('overview.pending.subtitle')">
      <p v-if="pendingProvisioning.count === 0" class="overview__empty">
        {{ t("overview.pending.none") }}
      </p>
      <template v-else>
        <p class="overview__pending-count">
          {{ t("overview.pending.count", pendingProvisioning.count) }}
        </p>
        <ul class="overview__pending-list">
          <li v-for="company in pendingProvisioning.companies" :key="company.id">
            <span class="overview__pending-name">{{ company.name }}</span>
            <span class="overview__pending-missing">
              {{ t("overview.pending.missingLabel", { items: missingLabel(company.missing) }) }}
            </span>
          </li>
        </ul>
      </template>
    </SCard>
  </AppShell>
</template>

<style scoped>
.page-header {
  margin-bottom: var(--sft-space-5);
}

.page-header__title {
  margin: 0 0 var(--sft-space-2);
  font-size: var(--sft-font-size-2xl);
  font-weight: var(--sft-weight-semibold);
  line-height: var(--sft-leading-tight);
}

.page-header__subtitle {
  margin: 0;
  color: var(--sft-text-muted);
  font-size: var(--sft-font-size-sm);
}

.overview__cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
  gap: var(--sft-space-4);
  margin-bottom: var(--sft-space-4);
}

.stat-grid {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sft-space-5);
  margin: 0;
}

.stat dt {
  color: var(--sft-text-muted);
  font-size: var(--sft-font-size-xs);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.stat dd {
  margin: var(--sft-space-1) 0 0;
  font-size: var(--sft-font-size-2xl);
  font-weight: var(--sft-weight-semibold);
  font-variant-numeric: tabular-nums;
}

.overview__usage {
  margin-bottom: var(--sft-space-4);
}

.overview__empty {
  margin: 0;
  color: var(--sft-text-muted);
  font-size: var(--sft-font-size-sm);
}

.overview__pending-count {
  margin: 0 0 var(--sft-space-3);
  font-size: var(--sft-font-size-sm);
  font-weight: var(--sft-weight-medium);
}

.overview__pending-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sft-space-2);
}

.overview__pending-list li {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--sft-space-2);
  padding: var(--sft-space-2) var(--sft-space-3);
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-md);
  background: var(--sft-surface);
}

.overview__pending-name {
  font-weight: var(--sft-weight-medium);
}

.overview__pending-missing {
  color: var(--sft-text-muted);
  font-size: var(--sft-font-size-sm);
}
</style>
