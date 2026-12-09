<script setup lang="ts">
/**
 * The console app shell (SFT-38 §1): top bar (product, tenant, acting user,
 * EN | ES switcher) + sidebar navigation + page slot. Every Inertia page wraps
 * its content in this component; the session parts (user, tenant, locale) live
 * in the Pinia session store, hydrated from the Inertia shared props the server
 * sends on every visit (apps/networkcore/inertia.py).
 */
import { watch, watchEffect } from "vue";
import { Link } from "@inertiajs/vue3";
import { SBadge } from "soma-ui";
import { useI18n } from "vue-i18n";
import LanguageSwitcher from "./LanguageSwitcher.vue";
import { useSessionStore } from "../stores/session";
import { installLocale } from "../i18n";
import type { AppLocale, AppSection, SharedUser } from "../types";

const props = defineProps<{
  user: SharedUser | null;
  locale: AppLocale;
  active: AppSection;
}>();

const { t } = useI18n();
const session = useSessionStore();

// The chrome reads session state from the Pinia store; keep it in lockstep with
// the shared props on every Inertia visit.
watchEffect(() => session.hydrate({ user: props.user, locale: props.locale }));

// Locale chunks load lazily (SFT-38 §3): activate the server-chosen locale on mount
// and whenever a visit changes it (e.g. after the EN | ES switcher round-trips).
watch(
  () => props.locale,
  (locale) => {
    void installLocale(locale);
  },
  { immediate: true },
);
</script>

<template>
  <div class="app-shell">
    <header class="app-shell__top">
      <span class="app-shell__product">{{ t("shell.product") }}</span>
      <div class="app-shell__identity">
        <SBadge v-if="session.tenant" tone="neutral">{{ session.tenant.name }}</SBadge>
        <SBadge v-if="session.user?.isSuperuser" tone="ok">{{ t("shell.sysAdmin") }}</SBadge>
        <span class="app-shell__user">
          {{ t("shell.signedInAs", { name: session.displayName }) }}
        </span>
        <LanguageSwitcher :locale="props.locale" />
      </div>
    </header>
    <div class="app-shell__body">
      <nav class="app-shell__nav" :aria-label="t('shell.mainNavigation')">
        <ul>
          <li>
            <Link
              href="/core/console"
              class="app-shell__nav-link"
              :class="{ 'is-active': props.active === 'overview' }"
              :aria-current="props.active === 'overview' ? 'page' : undefined"
            >
              {{ t("nav.overview") }}
            </Link>
          </li>
          <li>
            <Link
              href="/core/console/companies"
              class="app-shell__nav-link"
              :class="{ 'is-active': props.active === 'companies' }"
              :aria-current="props.active === 'companies' ? 'page' : undefined"
            >
              {{ t("nav.companies") }}
            </Link>
          </li>
          <li>
            <!-- The company wizard is the Inertia console page (SFT-38
                 flagship screen) — an Inertia visit like the rest. -->
            <Link
              href="/core/wizard"
              class="app-shell__nav-link"
              :class="{ 'is-active': props.active === 'wizard' }"
              :aria-current="props.active === 'wizard' ? 'page' : undefined"
            >
              {{ t("nav.wizard") }}
            </Link>
          </li>
          <li>
            <Link
              href="/core/console/settings"
              class="app-shell__nav-link"
              :class="{ 'is-active': props.active === 'settings' }"
              :aria-current="props.active === 'settings' ? 'page' : undefined"
            >
              {{ t("nav.settings") }}
            </Link>
          </li>
        </ul>
      </nav>
      <main class="app-shell__main">
        <slot />
      </main>
    </div>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--sft-bg);
  color: var(--sft-text);
  font-family: var(--sft-font-sans);
}

.app-shell__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sft-space-4);
  padding: var(--sft-space-3) var(--sft-space-5);
  border-bottom: 1px solid var(--sft-border);
  background: var(--sft-surface);
}

.app-shell__product {
  font-size: var(--sft-font-size-lg);
  font-weight: var(--sft-weight-semibold);
  letter-spacing: 0.01em;
}

.app-shell__identity {
  display: flex;
  align-items: center;
  gap: var(--sft-space-3);
  flex-wrap: wrap;
}

.app-shell__user {
  color: var(--sft-text-muted);
  font-size: var(--sft-font-size-sm);
}

.app-shell__body {
  display: flex;
  flex: 1;
  min-height: 0;
}

.app-shell__nav {
  width: 15rem;
  flex-shrink: 0;
  padding: var(--sft-space-4) var(--sft-space-3);
  border-right: 1px solid var(--sft-border);
  background: var(--sft-surface-sunken);
}

.app-shell__nav ul {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sft-space-1);
}

.app-shell__nav-link {
  display: block;
  padding: var(--sft-space-2) var(--sft-space-3);
  border-radius: var(--sft-radius-md);
  color: var(--sft-text-muted);
  font-size: var(--sft-font-size-sm);
  font-weight: var(--sft-weight-medium);
  text-decoration: none;
  transition: background var(--sft-duration-base) var(--sft-ease),
    color var(--sft-duration-base) var(--sft-ease);
}

.app-shell__nav-link:hover {
  background: var(--sft-surface-raised);
  color: var(--sft-text);
}

.app-shell__nav-link.is-active {
  background: var(--sft-brand-surface);
  color: var(--sft-brand);
}

.app-shell__main {
  flex: 1;
  min-width: 0;
  padding: var(--sft-space-5);
}
</style>
