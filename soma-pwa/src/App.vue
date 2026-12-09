<script setup lang="ts">
/**
 * The field PWA shell (SFT-38): product chrome plus the REAL network state —
 * `navigator.onLine` watched through the browser online/offline events. No
 * scanner or capture UI is invented here: those flows port from the scanner
 * client after the console wave, and this shell says exactly what exists.
 * Composition is soma-ui components + token utilities only (REQ-UI-01); every
 * visible string comes from the vue-i18n catalogs (REQ-I18N-01).
 */
import { onMounted, onUnmounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { SBadge, SCard, SThemeToggle } from "soma-ui";
import { currentTheme, setTheme } from "./theme";

const { t } = useI18n();

// Real connectivity state — false only when the browser says so.
const online = ref(window.navigator.onLine);
const onOnline = (): void => {
  online.value = true;
};
const onOffline = (): void => {
  online.value = false;
};

onMounted(() => {
  window.addEventListener("online", onOnline);
  window.addEventListener("offline", onOffline);
});

onUnmounted(() => {
  window.removeEventListener("online", onOnline);
  window.removeEventListener("offline", onOffline);
});
</script>

<template>
  <div class="mx-auto flex min-h-dvh max-w-3xl flex-col gap-6 p-6">
    <header class="flex items-center justify-between gap-4">
      <div>
        <p class="font-mono text-xs uppercase tracking-widest text-brand">
          {{ t("app.eyebrow") }}
        </p>
        <p class="font-display text-xl">{{ t("app.title") }}</p>
      </div>
      <SThemeToggle
        icon-only
        :model-value="currentTheme"
        :label="t('status.label')"
        @update:model-value="setTheme"
      />
    </header>

    <main class="flex flex-col gap-6">
      <section
        class="rounded-3xl border border-brand bg-chrome p-8 shadow-card"
        data-testid="pwa-hero"
      >
        <h1 class="font-display text-3xl">{{ t("app.title") }}</h1>
        <p class="mt-2 max-w-2xl text-muted">{{ t("app.lead") }}</p>
      </section>

      <SCard :title="t('status.title')" variant="panel">
        <div class="flex flex-col gap-2">
          <div class="flex items-center gap-3">
            <span class="text-sm text-muted">{{ t("status.label") }}</span>
            <SBadge :tone="online ? 'ok' : 'warn'" data-testid="pwa-connection">
              {{ online ? t("status.online") : t("status.offline") }}
            </SBadge>
          </div>
          <p class="text-sm text-muted">
            {{ online ? t("status.onlineHint") : t("status.offlineHint") }}
          </p>
        </div>
      </SCard>
    </main>
  </div>
</template>