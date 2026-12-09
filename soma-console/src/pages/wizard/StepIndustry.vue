<script setup lang="ts">
/**
 * Wizard step 2 — industry: the primary SRI-aligned vertical (the 28-key
 * catalog from apps/directory/verticals, domain data) plus the secondary
 * verticals as toggle chips.
 */
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { SCombobox, SField, SFilterChips, type SFilterChip, type SOption } from "soma-ui";
import { useWizardStore } from "../../stores/wizard";

const store = useWizardStore();
const { t } = useI18n();

const verticalOptions = computed<SOption[]>(() =>
  store.options.verticals.map((vertical) => ({ value: vertical.key, label: vertical.name })),
);

/** Secondary verticals are domain data (apps/directory/verticals names). */
const secondaryChips = computed<SFilterChip[]>(() =>
  store.options.verticals
    .filter((vertical) => vertical.key !== store.draft.industry)
    .map((vertical) => ({ value: vertical.key, label: vertical.name })),
);
</script>

<template>
  <div class="flex flex-col gap-5">
    <SField
      :label="t('wizard.industry.primaryLabel')"
      :hint="t('wizard.industry.primaryHint')"
      for="wiz-industry"
    >
      <SCombobox
        id="wiz-industry"
        v-model="store.draft.industry"
        :options="verticalOptions"
        :placeholder="t('wizard.industry.primaryPlaceholder')"
        name="industry"
      />
    </SField>

    <fieldset class="flex flex-col gap-3">
      <legend class="text-sm font-medium">{{ t("wizard.industry.secondaryLabel") }}</legend>
      <p class="text-xs text-muted">{{ t("wizard.industry.secondaryHint") }}</p>
      <SFilterChips
        :chips="secondaryChips"
        :model-value="store.draft.secondary_verticals"
        :label="t('wizard.industry.secondaryLabel')"
        @update:model-value="(values) => store.setListField('secondary_verticals', values)"
      />
    </fieldset>
  </div>
</template>
