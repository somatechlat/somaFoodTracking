<script setup lang="ts">
/**
 * EN | ES switcher in the app chrome (SFT-38 §3). The preference round-trip
 * itself (Django `set_language` + LanguagePreferenceMiddleware) lives in
 * src/composables/useLanguageSwitch.ts — shared with the Settings picker.
 */
import { SButton } from "soma-ui";
import { useI18n } from "vue-i18n";
import { switchLanguage } from "../composables/useLanguageSwitch";
import type { AppLocale } from "../types";

const props = defineProps<{ locale: AppLocale }>();

const { t } = useI18n();

const LANGUAGES: ReadonlyArray<{ code: AppLocale; labelKey: string }> = [
  { code: "en", labelKey: "shell.languageEnglish" },
  { code: "es", labelKey: "shell.languageSpanish" },
];
</script>

<template>
  <div class="language-switcher" role="group" :aria-label="t('shell.language')">
    <SButton
      v-for="language in LANGUAGES"
      :key="language.code"
      variant="ghost"
      size="sm"
      :lang="language.code"
      :aria-pressed="language.code === props.locale ? 'true' : 'false'"
      @click="switchLanguage(language.code, props.locale)"
    >
      {{ t(language.labelKey) }}
    </SButton>
  </div>
</template>

<style scoped>
.language-switcher {
  display: inline-flex;
  gap: var(--sft-space-1);
}
</style>
