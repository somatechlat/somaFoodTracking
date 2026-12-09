<script setup lang="ts">
/**
 * Wizard step 4 — product modules first (DEC-L30: the product centers on the
 * Tenant × Module assignments). These are the provisioning feature toggles of
 * the domain spec (apps.farm.wizard.WIZARD_FEATURES → spec.features →
 * apps.core.features.set_feature).
 */
import { useI18n } from "vue-i18n";
import { SCard, SToggle } from "soma-ui";
import { useWizardStore } from "../../stores/wizard";

const store = useWizardStore();
const { t } = useI18n();
</script>

<template>
  <div class="flex flex-col gap-5">
    <p class="text-sm text-muted">{{ t("wizard.modules.lead") }}</p>
    <div class="grid gap-3 lg:grid-cols-2">
      <SCard
        v-for="key in store.options.features"
        :key="key"
        variant="panel"
        :brand-hover="store.draft.features[key] === true"
      >
        <!-- Feature switches are real on/off toggles (role="switch") — the
             catalog label + hint live on the control itself. -->
        <SToggle
          :id="`wiz-feature-${key}`"
          :model-value="store.draft.features[key] === true"
          :label="t(`wizard.features.${key}.name`)"
          :hint="t(`wizard.features.${key}.hint`)"
          @update:model-value="(on) => store.setFeature(key, on)"
        />
      </SCard>
    </div>
  </div>
</template>
