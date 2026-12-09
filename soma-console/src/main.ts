import { createApp, h, type DefineComponent } from "vue";
import { createInertiaApp } from "@inertiajs/vue3";
import { http } from "@inertiajs/core";
import { createPinia } from "pinia";
import { SomaUi } from "soma-ui";
import "./theme.css";
import { applyTheme } from "./composables/useTheme";
import { i18n, installLocale, isAppLocale } from "./i18n";
import type { AppLocale, SharedProps } from "./types";

// Django CSRF (SFT-38 §1): the Inertia v3 client defaults to Laravel's XSRF
// cookie/header names — point it at Django's (inertia-django server setup).
http.setClient({ xsrfCookieName: "csrftoken", xsrfHeaderName: "X-CSRFToken" });

/** Initial locale from the shared props the server embedded in the root template. */
function initialLocale(): AppLocale {
  const el = document.querySelector<HTMLScriptElement>("script[data-page='app']");
  try {
    const page = el?.textContent
      ? (JSON.parse(el.textContent) as { props?: Partial<SharedProps> })
      : null;
    const locale = page?.props?.locale;
    return isAppLocale(locale) ? locale : "es"; // §2.3: Español (LatAm) is the default
  } catch {
    return "es";
  }
}

const pages = import.meta.glob<{ default: DefineComponent }>("./pages/**/*.vue", {
  eager: true,
});

async function boot(): Promise<void> {
  // Apply the stored theme preference (dark/light/system) before first paint.
  applyTheme();
  // Lazy locale chunk (SFT-38 §3): load the active locale before first render.
  await installLocale(initialLocale());
  await createInertiaApp({
    resolve: (name: string) => {
      const page = pages[`./pages/${name}.vue`];
      if (!page) throw new Error(`Unknown Inertia page component: ${name}`);
      return page;
    },
    setup({ el, App, props, plugin }) {
      return createApp({ render: () => h(App, props) })
        .use(plugin)
        .use(createPinia())
        .use(i18n)
        .use(SomaUi, { i18n })
        .mount(el);
    },
  });
}

// Browse via Django (the root template embeds the page object); the Vite dev
// server only serves modules in development.
void boot();
