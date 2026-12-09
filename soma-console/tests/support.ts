/**
 * Shared test support for the soma-console page tests (SFT-38 §5).
 *
 * Pages get their data as Inertia props, so tests mount them directly with
 * fixture props. Only the Inertia `Link` component is mocked (a plain anchor):
 * everything else — soma-ui components, vue-i18n catalogs, Pinia — is the real
 * stack.
 */
import { defineComponent, h, type Component } from "vue";
import { mount, type VueWrapper } from "@vue/test-utils";
import { createPinia } from "pinia";
import { SomaUi } from "soma-ui";
import { i18n, installLocale } from "../src/i18n";
import type { SharedProps, SharedUser } from "../src/types";

/** `Link` stub: renders the anchor an Inertia visit would navigate with. */
export const inertiaLinkStub = defineComponent({
  props: { href: { type: String, required: true } },
  setup(props, { slots }) {
    return () => h("a", { href: props.href }, slots.default?.());
  },
});
export const sysadmin: SharedUser = {
  id: "u-1",
  username: "inertia_sysadmin",
  displayName: "Ada Admin",
  email: "ada@example.com",
  role: "sys_admin",
  isSuperuser: true,
  language: "en",
  tenant: null,
};

export const tenantAdmin: SharedUser = {
  id: "u-2",
  username: "inertia_admin",
  displayName: "Tina Tenant",
  email: "tina@example.com",
  role: "tenant_admin",
  isSuperuser: false,
  language: "es",
  tenant: { id: "t-1", name: "Soma Farms", slug: "soma-farms" },
};

export function sharedProps(overrides: Partial<SharedProps> = {}): SharedProps {
  return { user: sysadmin, locale: "en", ...overrides };
}

/** Mount a page the way the Inertia runtime would: real plugins, fixture props. */
export async function mountPage<P extends object>(
  page: Component,
  props: P & SharedProps,
): Promise<VueWrapper> {
  await installLocale(props.locale);
  return mount(page, {
    props,
    // Attached to the document (like the real app): form submission, focus and
    // toast rendering behave exactly as in the browser.
    attachTo: document.body,
    global: {
      plugins: [i18n, createPinia(), [SomaUi, { i18n }]],
    },
  });
}
