<script setup lang="ts">
/**
 * The company provisioning wizard (SFT-38 flagship screen): the SYS ADMIN
 * flow over the Inertia route /core/wizard — RUC + live SRI lookup → industry
 * → vertical details (cannabis gates, AM 003-2025) → modules first (DEC-L30)
 * → users → review + save through the domain service.
 *
 * Composition is soma-ui components + token utilities only (REQ-UI-01); all
 * strings come from the vue-i18n catalogs (REQ-I18N-01).
 */
import { computed, watch } from "vue";
import { useI18n } from "vue-i18n";
import { SButton, SCard, SWizardStepper, SToast, type SWizardStep } from "soma-ui";
import AppShell from "../shell/AppShell.vue";
import StepCompany from "./wizard/StepCompany.vue";
import StepIndustry from "./wizard/StepIndustry.vue";
import StepVerticals from "./wizard/StepVerticals.vue";
import StepModules from "./wizard/StepModules.vue";
import StepUsers from "./wizard/StepUsers.vue";
import StepReview from "./wizard/StepReview.vue";
import { useWizardStore, WIZARD_STEPS } from "../stores/wizard";
import type { CoreWizardProps, SharedProps } from "../types";

const props = defineProps<CoreWizardProps & SharedProps>();
const { t } = useI18n();
const store = useWizardStore();

// Seed from the server props on first render and on every Inertia visit (e.g.
// reopening an existing company with ?org=).
watch(
  () => [props.state, props.options] as const,
  () => {
    store.init({ state: props.state, orgId: props.orgId, options: props.options });
  },
  { immediate: true },
);

function stepLabel(index: number): string {
  return String(index).padStart(2, "0");
}

// The official soma-ui stepper (SWizardStepper) receives the translated step
// labels; its select contract matches the wizard store's 1-based goTo.
const wizardSteps = computed<SWizardStep[]>(() =>
  WIZARD_STEPS.map((key) => ({ value: key, label: t(`wizard.steps.${key}.title`) })),
);
</script>

<template>
  <AppShell :user="props.user" :locale="props.locale" active="wizard">
    <div class="mx-auto flex max-w-5xl flex-col gap-6">
      <header
        class="rounded-3xl border border-brand bg-chrome p-8 shadow-card"
        data-testid="wizard-hero"
      >
        <p class="font-mono text-xs uppercase tracking-widest text-brand">
          {{ t("wizard.hero.eyebrow") }}
        </p>
        <h1 class="mt-2 font-display text-3xl">{{ t("wizard.hero.title") }}</h1>
        <p class="mt-2 max-w-2xl text-muted">{{ t("wizard.hero.lead") }}</p>
      </header>

      <SWizardStepper
        :steps="wizardSteps"
        :current="store.step"
        :label="t('wizard.stepper.label')"
        @select="store.goTo"
      />

      <section class="flex flex-col gap-4">
        <header>
          <p class="font-mono text-xs uppercase tracking-widest text-brand">
            {{
              t("wizard.stepOf", {
                current: stepLabel(store.step),
                total: stepLabel(WIZARD_STEPS.length),
              })
            }}
          </p>
          <h2 class="mt-1 font-display text-2xl">{{ t(`wizard.steps.${store.stepKey}.title`) }}</h2>
          <p class="mt-1 text-muted">{{ t(`wizard.steps.${store.stepKey}.lead`) }}</p>
        </header>

        <SCard variant="panel">
          <StepCompany v-if="store.stepKey === 'company'" />
          <StepIndustry v-else-if="store.stepKey === 'industry'" />
          <StepVerticals v-else-if="store.stepKey === 'verticals'" />
          <StepModules v-else-if="store.stepKey === 'modules'" />
          <StepUsers v-else-if="store.stepKey === 'users'" />
          <StepReview v-else />
        </SCard>
      </section>

      <ul v-if="store.visibleErrors.length" class="flex flex-col gap-1" role="alert">
        <li v-for="(error, index) in store.visibleErrors" :key="index" class="text-sm text-danger">
          {{ t(error.key, error.params ?? {}) }}
        </li>
      </ul>

      <footer class="flex items-center justify-between gap-3">
        <SButton variant="secondary" :disabled="store.step === 1" @click="store.back()">
          {{ t("wizard.nav.back") }}
        </SButton>
        <SButton v-if="!store.isLastStep" variant="cta" @click="store.next()">
          {{ t("wizard.nav.next") }}
        </SButton>
      </footer>
    </div>
    <SToast />
  </AppShell>
</template>
