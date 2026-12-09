<script setup lang="ts">
/**
 * Settings — language card (REQ-UI-05): the EN | ES picker. The choice
 * persists server-side on the signed-in SomaUser through Django's
 * `set_language` round-trip (src/composables/useLanguageSwitch.ts) — the same
 * mechanism as the app-chrome switcher.
 */
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { SCard, SSegmentedControl, type SSegment } from "soma-ui";
import { switchLanguage } from "../../composables/useLanguageSwitch";
import type { AppLocale } from "../../types";

const props = defineProps<{ locale: AppLocale }>();

const { t } = useI18n();

const languageOptions = computed<SSegment[]>(() => [
  { value: "es", label: t("shell.languageSpanish") },
  { value: "en", label: t("shell.languageEnglish") },
]);

function pick(value: string): void {
  if (value === "es" || value === "en") switchLanguage(value, props.locale);
}
</script>

<template>
  <SCard :title="t('settings.language.title')" :subtitle="t('settings.language.lead')" variant="panel">
    <SSegmentedControl
      :options="languageOptions"
      :model-value="props.locale"
      :label="t('shell.language')"
      @update:model-value="pick"
    />
  </SCard>
</template>
