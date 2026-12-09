<script setup lang="ts">
/**
 * The console Settings area (REQ-UI-05): profile, language, theme
 * (dark/light/system), password change and tenant info (read-only) — a thin
 * orchestrator over one card per concern (src/pages/settings/). Composition is
 * soma-ui components + token utilities only (REQ-UI-01); all strings come from
 * the vue-i18n catalogs (REQ-I18N-01).
 */
import { useI18n } from "vue-i18n";
import { SToast } from "soma-ui";
import AppShell from "../shell/AppShell.vue";
import LanguageCard from "./settings/LanguageCard.vue";
import PasswordCard from "./settings/PasswordCard.vue";
import ProfileCard from "./settings/ProfileCard.vue";
import TenantCard from "./settings/TenantCard.vue";
import ThemeCard from "./settings/ThemeCard.vue";
import type { SettingsProps, SharedProps } from "../types";

const props = defineProps<SettingsProps & SharedProps>();
const { t } = useI18n();
</script>

<template>
  <AppShell :user="props.user" :locale="props.locale" active="settings">
    <div class="mx-auto flex max-w-5xl flex-col gap-6">
      <header
        class="rounded-3xl border border-brand bg-chrome p-8 shadow-card"
        data-testid="settings-hero"
      >
        <p class="font-mono text-xs uppercase tracking-widest text-brand">
          {{ t("settings.hero.eyebrow") }}
        </p>
        <h1 class="mt-2 font-display text-3xl">{{ t("settings.hero.title") }}</h1>
        <p class="mt-2 max-w-2xl text-muted">{{ t("settings.hero.lead") }}</p>
      </header>

      <ProfileCard :profile="props.profile" />
      <LanguageCard :locale="props.locale" />
      <ThemeCard />
      <PasswordCard />
      <TenantCard :tenant="props.tenant" :organizations="props.organizations" />
    </div>
    <SToast />
  </AppShell>
</template>
