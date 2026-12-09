<script setup lang="ts">
/**
 * Settings — theme card (REQ-UI-05: dark / light / system). The official
 * SThemeToggle picks dark/light (iconOnly for the settings row); the
 * "follow system" switch maps the third state onto the OS `prefers-color-scheme`
 * (src/composables/useTheme.ts applies `data-theme` on the document root).
 */
import { useI18n } from "vue-i18n";
import { SCard, SThemeToggle, SToggle, type STheme } from "soma-ui";
import {
  preference,
  resolvedTheme,
  setThemePreference,
} from "../../composables/useTheme";

const { t } = useI18n();

function pickTheme(theme: STheme): void {
  // An explicit choice leaves "follow system" — the switch reflects it.
  setThemePreference(theme);
}

function setFollowSystem(on: boolean): void {
  setThemePreference(on ? "system" : resolvedTheme.value);
}
</script>

<template>
  <SCard :title="t('settings.theme.title')" :subtitle="t('settings.theme.lead')" variant="panel">
    <div class="flex flex-col gap-4">
      <SThemeToggle
        icon-only
        :model-value="resolvedTheme"
        :label="t('settings.theme.picker')"
        @update:model-value="pickTheme"
      />
      <SToggle
        id="set-theme-system"
        :model-value="preference === 'system'"
        :label="t('settings.theme.followSystem')"
        :hint="t('settings.theme.followSystemHint')"
        @update:model-value="setFollowSystem"
      />
    </div>
  </SCard>
</template>
