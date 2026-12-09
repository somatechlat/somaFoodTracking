<script setup lang="ts">
/**
 * Wizard step 6 — review & save: the full spec summarized, then the ONE write
 * path (apps.core.provisioning.provision_company via
 * apps/networkcore/wizard_ui.core_wizard_save). Domain diagnostics render
 * verbatim as data; every label around them comes from the catalog.
 */
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { SBadge, SButton, SCard, useToast } from "soma-ui";
import { useWizardStore } from "../../stores/wizard";

const store = useWizardStore();
const { t } = useI18n();
const toast = useToast();

const industryName = computed(
  () =>
    store.options.verticals.find((vertical) => vertical.key === store.draft.industry)?.name ??
    store.draft.industry,
);

const enabledFeatures = computed(() =>
  store.options.features.filter((key) => store.draft.features[key] === true),
);

const typedLicenses = computed(() =>
  store.options.licenses.filter((license) => (store.draft.licenses[license.code]?.number ?? "").trim()),
);

async function onSave(): Promise<void> {
  const ok = await store.save();
  if (ok) {
    toast.success(t("wizard.report.toastSuccess"));
  } else {
    toast.error(t("wizard.report.toastError"));
  }
}
</script>

<template>
  <div class="flex flex-col gap-5">
    <section v-if="store.report" class="flex flex-col gap-3">
      <SCard
        featured
        :label="t('wizard.report.label')"
        :title="store.report.created ? t('wizard.report.created') : t('wizard.report.reprovisioned')"
        :subtitle="t('wizard.report.subtitle', { tenant: store.report.tenant.name })"
      >
        <dl class="grid gap-x-6 gap-y-1 sm:grid-cols-2">
          <dt class="text-xs text-muted">{{ t("wizard.report.legalName") }}</dt>
          <dd class="text-sm">{{ store.report.legalName }}</dd>
          <dt class="text-xs text-muted">{{ t("wizard.report.ruc") }}</dt>
          <dd class="text-sm">{{ store.report.ruc }}</dd>
          <dt class="text-xs text-muted">{{ t("wizard.report.owner") }}</dt>
          <dd class="text-sm">{{ store.report.owner || t("wizard.report.ownerNone") }}</dd>
        </dl>
        <div v-if="store.report.changes.length" class="mt-3">
          <h4 class="text-xs text-muted">{{ t("wizard.report.changes") }}</h4>
          <ul class="mt-1 flex flex-col gap-1">
            <li v-for="change in store.report.changes" :key="change" class="text-sm">{{ change }}</li>
          </ul>
        </div>
        <div v-if="store.report.invite" class="mt-3">
          <SBadge :tone="store.report.invite.mode === 'failed' ? 'danger' : 'ok'">
            {{ t(`wizard.report.invite.${store.report.invite.mode}`) }}
          </SBadge>
          <p class="mt-1 text-sm">{{ store.report.invite.detail }}</p>
          <p v-if="store.report.invite.error" class="text-sm text-danger">
            {{ store.report.invite.error }}
          </p>
        </div>
        <p class="mt-3 text-xs text-muted">{{ t("wizard.report.deliveryPolicy") }}</p>
        <template #footer>
          <SButton variant="secondary" @click="store.startOver()">
            {{ t("wizard.report.startOver") }}
          </SButton>
        </template>
      </SCard>
    </section>

    <section class="grid gap-3 sm:grid-cols-2">
      <SCard :label="t('wizard.steps.company.title')" variant="panel">
        <dl class="grid gap-x-6 gap-y-1">
          <dt class="text-xs text-muted">{{ t("wizard.company.rucLabel") }}</dt>
          <dd class="text-sm">{{ store.draft.ruc }}</dd>
          <dt class="text-xs text-muted">{{ t("wizard.company.legalNameLabel") }}</dt>
          <dd class="text-sm">{{ store.draft.legal_name }}</dd>
          <dt class="text-xs text-muted">{{ t("wizard.company.erpLabel") }}</dt>
          <dd class="text-sm">{{ store.draft.erp_ref || t("wizard.review.empty") }}</dd>
          <dt class="text-xs text-muted">{{ t("wizard.industry.primaryLabel") }}</dt>
          <dd class="text-sm">{{ industryName }}</dd>
        </dl>
      </SCard>

      <SCard :label="t('wizard.steps.verticals.title')" variant="panel">
        <dl class="grid gap-x-6 gap-y-1">
          <dt class="text-xs text-muted">{{ t("wizard.verticals.cropsLabel") }}</dt>
          <dd class="text-sm">
            {{
              store.draft.crops.map((key) => t(`wizard.crops.${key}`)).join(", ") ||
              t("wizard.review.empty")
            }}
          </dd>
          <dt class="text-xs text-muted">{{ t("wizard.verticals.segmentsLabel") }}</dt>
          <dd class="text-sm">
            {{
              store.draft.segments.map((key) => t(`wizard.segments.${key}`)).join(", ") ||
              t("wizard.review.empty")
            }}
          </dd>
          <dt class="text-xs text-muted">{{ t("wizard.verticals.licensesLabel") }}</dt>
          <dd class="text-sm">
            {{
              typedLicenses
                .map((license) => t("wizard.license.label", { n: license.regulationNumber }))
                .join(", ") || t("wizard.review.empty")
            }}
          </dd>
        </dl>
      </SCard>

      <SCard :label="t('wizard.steps.modules.title')" variant="panel">
        <p class="text-sm">
          {{
            enabledFeatures.map((key) => t(`wizard.features.${key}.name`)).join(", ") ||
            t("wizard.review.empty")
          }}
        </p>
      </SCard>

      <SCard :label="t('wizard.steps.users.title')" variant="panel">
        <dl class="grid gap-x-6 gap-y-1">
          <dt class="text-xs text-muted">{{ t("wizard.users.usernameLabel") }}</dt>
          <dd class="text-sm">{{ store.draft.owner_username || t("wizard.review.empty") }}</dd>
          <dt class="text-xs text-muted">{{ t("wizard.users.emailLabel") }}</dt>
          <dd class="text-sm">{{ store.draft.owner_email || t("wizard.review.empty") }}</dd>
        </dl>
      </SCard>
    </section>

    <ul v-if="store.saveErrors.length" class="flex flex-col gap-1" role="alert">
      <li v-for="(error, index) in store.saveErrors" :key="index" class="text-sm text-danger">
        {{ t(error.key, error.params ?? {}) }}
      </li>
    </ul>

    <div>
      <SButton variant="cta" :loading="store.saving" @click="onSave()">
        {{ t("wizard.review.save") }}
      </SButton>
    </div>
  </div>
</template>
