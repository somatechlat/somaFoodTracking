<script setup lang="ts">
/**
 * Settings — tenant card (REQ-UI-05: tenant info is READ-ONLY). The company,
 * its slug/status and its organizations are real rows (apps.directory models)
 * rendered as data; the labels/chrome come from the catalog.
 */
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { SBadge, SCard, STable, type STableColumn, type STableRow } from "soma-ui";
import type { SettingsOrganization, SettingsTenant } from "../../types";

const props = defineProps<{
  tenant: SettingsTenant | null;
  organizations: SettingsOrganization[];
}>();

const { t } = useI18n();

const columns = computed<STableColumn[]>(() => [
  { key: "name", label: t("settings.tenant.orgName") },
  { key: "ruc", label: t("settings.tenant.orgRuc") },
]);

const organizationRows = computed<STableRow[]>(() =>
  props.organizations.map((org) => ({ name: org.name, ruc: org.ruc })),
);
</script>

<template>
  <SCard variant="panel" :title="t('settings.tenant.title')" :label="t('settings.tenant.readOnly')">
    <template v-if="props.tenant">
      <dl class="grid gap-4 sm:grid-cols-3">
        <div>
          <dt class="text-xs text-muted">{{ t("settings.tenant.name") }}</dt>
          <dd class="text-sm">{{ props.tenant.name }}</dd>
        </div>
        <div>
          <dt class="text-xs text-muted">{{ t("settings.tenant.slug") }}</dt>
          <dd class="font-mono text-sm">{{ props.tenant.slug }}</dd>
        </div>
        <div>
          <dt class="text-xs text-muted">{{ t("settings.tenant.status") }}</dt>
          <dd>
            <SBadge :tone="props.tenant.active ? 'ok' : 'neutral'">
              {{
                props.tenant.active
                  ? t("companies.table.statusActive")
                  : t("companies.table.statusInactive")
              }}
            </SBadge>
          </dd>
        </div>
      </dl>
      <section v-if="organizationRows.length" class="mt-4 flex flex-col gap-2">
        <h3 class="text-sm font-medium">{{ t("settings.tenant.organizations") }}</h3>
        <STable :columns="columns" :rows="organizationRows" />
      </section>
    </template>
    <p v-else class="text-muted">{{ t("settings.tenant.none") }}</p>
  </SCard>
</template>
