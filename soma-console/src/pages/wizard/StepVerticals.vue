<script setup lang="ts">
/**
 * Wizard step 3 — vertical details: multi-crop selection and the cannabis
 * capability gates (AM 003-2025): segments, the EXACT seven license types
 * with their typed fields, per-segment THC thresholds and the capability
 * requirements (apps/directory/capability.license_requirements).
 */
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import {
  SBadge,
  SCard,
  SCheckbox,
  SField,
  SFilterChips,
  SInput,
  type SFilterChip,
} from "soma-ui";
import { useWizardStore } from "../../stores/wizard";

const store = useWizardStore();
const { t } = useI18n();

const hasCannabis = computed(() => store.draft.crops.includes("cannabis"));

const cropChips = computed<SFilterChip[]>(() =>
  store.options.crops.map((crop) => ({ value: crop.key, label: t(`wizard.crops.${crop.key}`) })),
);

const regulationByCode = computed(() => {
  const map = new Map<string, number>();
  for (const license of store.options.licenses) {
    map.set(license.code, license.regulationNumber);
  }
  return map;
});

function licenseField(code: string, field: "number" | "issuer" | "issued_on" | "expires_on"): string {
  return store.draft.licenses[code]?.[field] ?? "";
}
</script>

<template>
  <div class="flex flex-col gap-6">
    <fieldset class="flex flex-col gap-3">
      <legend class="text-sm font-medium">{{ t("wizard.verticals.cropsLabel") }}</legend>
      <p class="text-xs text-muted">{{ t("wizard.verticals.cropsHint") }}</p>
      <SFilterChips
        :chips="cropChips"
        :model-value="store.draft.crops"
        :label="t('wizard.verticals.cropsLabel')"
        @update:model-value="(values) => store.setListField('crops', values)"
      />
    </fieldset>

    <template v-if="hasCannabis">
      <fieldset class="flex flex-col gap-3">
        <legend class="text-sm font-medium">{{ t("wizard.verticals.segmentsLabel") }}</legend>
        <p class="text-xs text-muted">{{ t("wizard.verticals.segmentsHint") }}</p>
        <div class="flex flex-col gap-2">
          <SCheckbox
            v-for="segment in store.options.segments"
            :id="`wiz-segment-${segment.key}`"
            :key="segment.key"
            :model-value="store.draft.segments.includes(segment.key)"
            :label="t(`wizard.segments.${segment.key}`)"
            @update:model-value="() => store.toggleListField('segments', segment.key)"
          />
        </div>
      </fieldset>

      <section class="flex flex-col gap-3">
        <h3 class="text-sm font-medium">{{ t("wizard.verticals.thcLabel") }}</h3>
        <div
          v-for="segment in store.options.segments"
          :key="segment.key"
          class="grid gap-3 sm:grid-cols-2"
        >
          <SField
            :label="t(`wizard.segments.${segment.key}`)"
            :hint="t('wizard.verticals.thcHint', { value: segment.thcDefault })"
            :for="`wiz-thc-${segment.key}`"
          >
            <SInput
              :id="`wiz-thc-${segment.key}`"
              :model-value="store.draft.thc[segment.key] ?? ''"
              @update:model-value="(value) => store.setThc(segment.key, String(value))"
            />
          </SField>
        </div>
      </section>

      <section class="flex flex-col gap-3">
        <h3 class="text-sm font-medium">{{ t("wizard.verticals.licensesLabel") }}</h3>
        <p class="text-xs text-muted">{{ t("wizard.verticals.licensesHint") }}</p>
        <SCard
          v-for="license in store.options.licenses"
          :key="license.code"
          :label="t('wizard.license.label', { n: license.regulationNumber })"
          variant="panel"
        >
          <!-- Domain data (AM 003-2025 verified names/conditions) renders as
               interpolation — labels/chrome come from the catalog only. -->
          <p class="text-md font-medium">{{ license.name }}</p>
          <p v-if="license.conditions" class="mt-1 text-xs text-muted">
            {{ license.conditions }}
          </p>
          <div class="mt-3 grid gap-3 sm:grid-cols-2">
            <SField :label="t('wizard.verticals.licenseNumber')" :for="`wiz-lic-${license.code}-number`">
              <SInput
                :id="`wiz-lic-${license.code}-number`"
                :model-value="licenseField(license.code, 'number')"
                @update:model-value="
                  (value) => store.setLicenseField(license.code, 'number', String(value))
                "
              />
            </SField>
            <SField :label="t('wizard.verticals.licenseIssuer')" :for="`wiz-lic-${license.code}-issuer`">
              <SInput
                :id="`wiz-lic-${license.code}-issuer`"
                :model-value="licenseField(license.code, 'issuer')"
                @update:model-value="
                  (value) => store.setLicenseField(license.code, 'issuer', String(value))
                "
              />
            </SField>
            <SField
              :label="t('wizard.verticals.licenseIssuedOn')"
              :hint="t('wizard.verticals.dateHint')"
              :for="`wiz-lic-${license.code}-issued`"
            >
              <SInput
                :id="`wiz-lic-${license.code}-issued`"
                :model-value="licenseField(license.code, 'issued_on')"
                :placeholder="t('wizard.verticals.datePlaceholder')"
                @update:model-value="
                  (value) => store.setLicenseField(license.code, 'issued_on', String(value))
                "
              />
            </SField>
            <SField
              :label="t('wizard.verticals.licenseExpiresOn')"
              :hint="t('wizard.verticals.dateHint')"
              :for="`wiz-lic-${license.code}-expires`"
            >
              <SInput
                :id="`wiz-lic-${license.code}-expires`"
                :model-value="licenseField(license.code, 'expires_on')"
                :placeholder="t('wizard.verticals.datePlaceholder')"
                @update:model-value="
                  (value) => store.setLicenseField(license.code, 'expires_on', String(value))
                "
              />
            </SField>
          </div>
        </SCard>
      </section>

      <section class="flex flex-col gap-3">
        <h3 class="text-sm font-medium">{{ t("wizard.verticals.capabilitiesLabel") }}</h3>
        <ul class="flex flex-col gap-2">
          <li
            v-for="gate in store.options.capabilities"
            :key="gate.operation"
            class="flex flex-wrap items-center gap-2 rounded-md border border-border bg-surface-sunken px-3 py-2"
          >
            <code class="font-mono text-xs text-muted">{{ gate.operation }}</code>
            <SBadge v-for="code in gate.required" :key="code" tone="neutral">
              {{ t("wizard.license.label", { n: regulationByCode.get(code) ?? code }) }}
            </SBadge>
          </li>
        </ul>
      </section>
    </template>
  </div>
</template>
