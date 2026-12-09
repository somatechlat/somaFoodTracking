/**
 * Field PWA bootstrap (SFT-38): theme + lazy locale before first paint, then
 * the app shell, then service-worker registration for offline caching
 * (public/sw.js — runtime caching of the shell, hashed assets and the
 * network-only API).
 */
import { createApp } from "vue";
import App from "./App.vue";
import "./theme.css";
import { applyTheme } from "./theme";
import { i18n, installLocale, isAppLocale } from "./i18n";
import type { AppLocale } from "./types";

/** Initial locale: the document language Django rendered (SFT-38 §3), es first. */
function initialLocale(): AppLocale {
  const lang = document.documentElement.lang;
  return isAppLocale(lang) ? lang : "es";
}

/** Register the service worker once the page is idle (never blocks first paint). */
function registerServiceWorker(): void {
  if (!("serviceWorker" in navigator)) return;
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {
      // Registration failure (e.g. unsupported context) leaves the app online
      // — honest degradation, no silent retry loops.
    });
  });
}

async function boot(): Promise<void> {
  applyTheme();
  await installLocale(initialLocale());
  createApp(App).use(i18n).mount("#app");
  registerServiceWorker();
}

void boot();