<script setup lang="ts">
/**
 * Wizard step 1 — company identity: RUC + LIVE SRI lookup (honest
 * degradation) + legal name / ERP reference. The lookup talks to the domain
 * service through the thin handler (apps/networkcore/wizard_ui.core_wizard_lookup
 * → apps.farm.wizard.lookup_ruc): when the SRI cannot answer nothing is
 * invented and the typed values stay exactly as typed.
 */
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { SBadge, SButton, SField, SInput } from "soma-ui";
import { useWizardStore } from "../../stores/wizard";

const store = useWizardStore();
const { t } = useI18n();

const statusTone = computed(() => {
  if (store.lookupStatus === "ok") return "ok" as const;
  if (store.lookupStatus === "invalid") return "danger" as const;
  return "warn" as const;
});

const showStatus = computed(() => store.lookupStatus !== "idle");
</script>

<template>
  <div class="flex flex-col gap-5">
    <div class="flex flex-wrap items-end gap-3">
      <div class="min-w-64 flex-1">
        <SField :label="t('wizard.company.rucLabel')" :hint="t('wizard.company.rucHint')" for="wiz-ruc">
          <SInput
            id="wiz-ruc"
            v-model="store.draft.ruc"
            name="ruc"
            :placeholder="t('wizard.company.rucPlaceholder')"
          />
        </SField>
      </div>
      <SButton :loading="store.lookupBusy" @click="store.lookup()">
        {{ t("wizard.company.lookup") }}
      </SButton>
    </div>

    <section
      v-if="showStatus"
      class="rounded-lg border border-border bg-surface-sunken p-4"
      aria-live="polite"
    >
      <div class="flex items-center gap-2">
        <SBadge :tone="statusTone">{{ t(`wizard.sri.${store.lookupStatus}`) }}</SBadge>
      </div>
      <dl v-if="store.lookupFacts.length" class="mt-3 grid gap-x-6 gap-y-1 sm:grid-cols-2">
        <template v-for="fact in store.lookupFacts" :key="fact.key">
          <dt class="text-xs text-muted">{{ t(`wizard.sri.facts.${fact.key}`) }}</dt>
          <dd class="text-sm">{{ fact.value }}</dd>
        </template>
      </dl>
    </section>

    <SField :label="t('wizard.company.legalNameLabel')" for="wiz-legal-name">
      <SInput
        id="wiz-legal-name"
        v-model="store.draft.legal_name"
        name="legal_name"
        :placeholder="t('wizard.company.legalNamePlaceholder')"
      />
    </SField>

    <SField
      :label="t('wizard.company.erpLabel')"
      :hint="t('wizard.company.erpHint')"
      for="wiz-erp"
    >
      <SInput
        id="wiz-erp"
        v-model="store.draft.erp_ref"
        name="erp_ref"
        :placeholder="t('wizard.company.erpPlaceholder')"
      />
    </SField>
  </div>
</template>
