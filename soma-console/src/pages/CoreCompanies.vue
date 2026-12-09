<script setup lang="ts">
/**
 * CoreCompanies — company KPIs + directory table (SFT-38 §4).
 *
 * Inertia page fed by apps/networkcore/console_ui._companies_props: one row per
 * Tenant with its organization RUC, active module assignments and user counts.
 * Read-only: identity writes stay in the Django wizard (core_wizard).
 */
import { computed } from "vue";
import { SBadge, SCard, STable, type STableColumn } from "soma-ui";
import { useI18n } from "vue-i18n";
import AppShell from "../shell/AppShell.vue";
import { formatDate, formatNumber } from "../format";
import type { CompaniesProps, CompanyRow, SharedProps } from "../types";

const props = defineProps<CompaniesProps & SharedProps>();

const { t, te } = useI18n();

const columns = computed<STableColumn[]>(() => [
  { key: "name", label: t("companies.table.name"), sortable: true },
  { key: "slug", label: t("companies.table.slug") },
  { key: "ruc", label: t("companies.table.ruc") },
  { key: "organizations", label: t("companies.table.organizations"), align: "right", sortable: true },
  { key: "modules", label: t("companies.table.modules") },
  { key: "users", label: t("companies.table.users"), align: "right", sortable: true },
  { key: "status", label: t("companies.table.status") },
  { key: "createdAt", label: t("companies.table.createdAt") },
]);

function moduleKeys(row: CompanyRow): string {
  return row.modules.length > 0 ? row.modules.join(", ") : t("companies.table.modulesEmpty");
}

function statusLabel(row: CompanyRow): string {
  return row.active ? t("companies.table.statusActive") : t("companies.table.statusInactive");
}

const stats = computed(() => [
  { key: "companies", value: props.totals.companies },
  { key: "active", value: props.totals.active },
  { key: "organizations", value: props.totals.organizations },
  { key: "users", value: props.totals.users },
  { key: "moduleAssignments", value: props.totals.moduleAssignments },
]);

function statLabel(key: string): string {
  return te(`companies.kpi.${key}`) ? t(`companies.kpi.${key}`) : key;
}
</script>

<template>
  <AppShell :user="user" :locale="locale" active="companies">
    <header class="page-header">
      <h1 class="page-header__title">{{ t("companies.title") }}</h1>
      <p class="page-header__subtitle">{{ t("companies.subtitle") }}</p>
    </header>

    <dl class="kpi-grid">
      <div v-for="stat in stats" :key="stat.key" class="stat">
        <dt>{{ statLabel(stat.key) }}</dt>
        <dd>{{ formatNumber(locale, stat.value) }}</dd>
      </div>
    </dl>

    <SCard class="companies__table">
      <STable
        :columns="columns"
        :rows="companies"
        row-key="id"
        :caption="t('companies.table.caption')"
      >
        <template #cell-organizations="{ value }">
          {{ formatNumber(locale, Number(value)) }}
        </template>
        <template #cell-modules="{ row }">
          {{ moduleKeys(row as CompanyRow) }}
        </template>
        <template #cell-users="{ value }">
          {{ formatNumber(locale, Number(value)) }}
        </template>
        <template #cell-status="{ row }">
          <SBadge :tone="(row as CompanyRow).active ? 'ok' : 'neutral'">
            {{ statusLabel(row as CompanyRow) }}
          </SBadge>
        </template>
        <template #cell-createdAt="{ value }">
          {{ formatDate(locale, String(value)) }}
        </template>
      </STable>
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

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr));
  gap: var(--sft-space-4);
  margin: 0 0 var(--sft-space-5);
}

.stat {
  padding: var(--sft-space-4);
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-md);
  background: var(--sft-surface);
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

.companies__table {
  padding: 0;
}
</style>
