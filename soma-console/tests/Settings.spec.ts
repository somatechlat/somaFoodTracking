/**
 * Settings page tests (REQ-UI-05): profile, language, theme (dark/light/
 * system), password change and read-only tenant info. Only the Inertia `Link`/
 * `router` are mocked — soma-ui, vue-i18n, Pinia and the theme composable are
 * the real stack; writes go through fetch, stubbed at the network boundary
 * with the exact handler payloads (apps/networkcore/settings_ui.py).
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { flushPromises } from "@vue/test-utils";
import Settings from "../src/pages/Settings.vue";
import { setThemePreference } from "../src/composables/useTheme";
import type { SettingsProps, SharedProps } from "../src/types";
import { mountPage, sharedProps, sysadmin, tenantAdmin } from "./support";

const { routerReload } = vi.hoisted(() => ({ routerReload: vi.fn() }));

vi.mock("@inertiajs/vue3", async () => {
  const { inertiaLinkStub } = await import("./support");
  return { Link: inertiaLinkStub, router: { reload: routerReload } };
});

const settingsProps: SettingsProps = {
  profile: {
    username: "inertia_sysadmin",
    displayName: "Ada Admin",
    email: "ada@example.com",
    role: "field_operator",
    isSuperuser: true,
  },
  tenant: { id: "t-1", name: "Soma Farms", slug: "soma-farms", active: true },
  organizations: [{ id: "o-1", name: "Soma Farms HQ", ruc: "1793125212001" }],
};

function props(overrides: Partial<SettingsProps & SharedProps> = {}): SettingsProps & SharedProps {
  return { ...settingsProps, ...sharedProps({ user: sysadmin, locale: "es" }), ...overrides };
}

function mockFetch(handler: (url: string, body: Record<string, unknown>) => unknown) {
  return vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
    return new Response(JSON.stringify(handler(String(input), body)), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  });
}

beforeEach(() => {
  setThemePreference("dark");
  routerReload.mockClear();
});

afterEach(() => {
  vi.restoreAllMocks();
});

function button(wrapper: Awaited<ReturnType<typeof mountPage>>, label: string) {
  const found = wrapper.findAll("button").filter((b) => b.text().trim() === label);
  expect(found).toHaveLength(1);
  return found[0]!;
}

describe("Settings", () => {
  it("renders the hero and every settings card in Spanish (default)", async () => {
    const wrapper = await mountPage(Settings, props());
    const text = wrapper.text();
    expect(wrapper.find('[data-testid="settings-hero"]').exists()).toBe(true);
    expect(text).toContain("Ajustes");
    expect(text).toContain("Perfil");
    expect(text).toContain("Idioma");
    expect(text).toContain("Tema");
    expect(text).toContain("Contraseña");
    expect(text).toContain("Empresa");
    expect(text).toContain("Solo lectura");
    // Tenant info is read-only REAL data.
    expect(text).toContain("Soma Farms");
    expect(text).toContain("1793125212001");
  });

  it("saves the profile and refreshes the Inertia props", async () => {
    const spy = mockFetch((url) => {
      expect(url).toContain("/core/console/settings/profile");
      return { ok: true, profile: settingsProps.profile };
    });
    const wrapper = await mountPage(Settings, props());
    await wrapper.get("#set-display-name").setValue("Ada Lovelace");
    await button(wrapper, "Guardar cambios").trigger("click");
    await flushPromises();

    const [, init] = spy.mock.calls[0]!;
    expect(JSON.parse(String(init?.body))).toEqual({
      displayName: "Ada Lovelace",
      email: "ada@example.com",
    });
    expect(routerReload).toHaveBeenCalledTimes(1);
    expect(wrapper.text()).toContain("Perfil actualizado.");
  });

  it("surfaces profile refusals as catalog strings", async () => {
    mockFetch(() => ({ ok: false, errors: [{ key: "settings.profile.errors.emailInvalid" }] }));
    const wrapper = await mountPage(Settings, props());
    await wrapper.get("#set-email").setValue("not-an-email");
    await button(wrapper, "Guardar cambios").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("El correo electrónico no es válido.");
    expect(routerReload).not.toHaveBeenCalled();
  });

  it("labels known role codes from the catalog (data fallback for unknown)", async () => {
    const wrapper = await mountPage(
      Settings,
      props({
        ...sharedProps({ user: tenantAdmin, locale: "es" }),
        profile: {
          username: "inertia_admin",
          displayName: "Tina Tenant",
          email: "tina@example.com",
          role: "tenant_admin",
          isSuperuser: false,
        },
      }),
    );
    expect(wrapper.text()).toContain("Administrador de la empresa");
  });

  it("requires matching new passwords before any request", async () => {
    const spy = mockFetch(() => ({ ok: true }));
    const wrapper = await mountPage(Settings, props());
    await wrapper.get("#set-password-new").setValue("SomaFarm!2026");
    await wrapper.get("#set-password-confirm").setValue("SomaFarm!2027");
    await button(wrapper, "Cambiar contraseña").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Las contraseñas nuevas no coinciden.");
    expect(spy).not.toHaveBeenCalled();
  });

  it("changes the password through the domain and clears the form", async () => {
    const spy = mockFetch((url) => {
      expect(url).toContain("/core/console/settings/password");
      return { ok: true };
    });
    const wrapper = await mountPage(Settings, props());
    await wrapper.get("#set-password-current").setValue("SomaFarm!2025");
    await wrapper.get("#set-password-new").setValue("SomaFarm!2026");
    await wrapper.get("#set-password-confirm").setValue("SomaFarm!2026");
    await button(wrapper, "Cambiar contraseña").trigger("click");
    await flushPromises();

    const [, init] = spy.mock.calls[0]!;
    expect(JSON.parse(String(init?.body))).toEqual({
      currentPassword: "SomaFarm!2025",
      newPassword: "SomaFarm!2026",
    });
    expect(wrapper.text()).toContain("Contraseña actualizada.");
    expect((wrapper.get("#set-password-new").element as HTMLInputElement).value).toBe("");
  });

  it("renders the G-SEC-07 policy detail verbatim on refusal", async () => {
    mockFetch(() => ({
      ok: false,
      errors: [
        {
          key: "settings.password.errors.policy",
          params: {
            detail: "Password policy violation: must be at least 12 characters long",
          },
        },
      ],
    }));
    const wrapper = await mountPage(Settings, props());
    await wrapper.get("#set-password-current").setValue("SomaFarm!2025");
    await wrapper.get("#set-password-new").setValue("short");
    await wrapper.get("#set-password-confirm").setValue("short");
    await button(wrapper, "Cambiar contraseña").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain(
      "La contraseña no cumple la política: Password policy violation: must be at least 12 characters long",
    );
    expect(wrapper.text()).not.toContain("Contraseña actualizada.");
  });

  it("applies explicit theme picks to the document root and persists them", async () => {
    const wrapper = await mountPage(Settings, props());
    await button(wrapper, "Tema claro").trigger("click");
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(window.localStorage.getItem("soma-console.theme")).toBe("light");

    await button(wrapper, "Tema oscuro").trigger("click");
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(window.localStorage.getItem("soma-console.theme")).toBe("dark");
  });

  it("follows the system theme from the toggle row (dark/light/system)", async () => {
    const wrapper = await mountPage(Settings, props());
    await wrapper.get("#set-theme-system").setValue(true);
    expect(window.localStorage.getItem("soma-console.theme")).toBe("system");
    const systemIsLight = window.matchMedia("(prefers-color-scheme: light)").matches;
    expect(document.documentElement.dataset.theme).toBe(systemIsLight ? "light" : "dark");

    // Turning it off keeps the theme on screen as the explicit choice.
    await wrapper.get("#set-theme-system").setValue(false);
    expect(window.localStorage.getItem("soma-console.theme")).toBe(systemIsLight ? "light" : "dark");
  });

  it("shows the language picker with both locales", async () => {
    const wrapper = await mountPage(Settings, props());
    expect(wrapper.text()).toContain("Español");
    expect(wrapper.text()).toContain("English");
  });

  it("renders the platform-scope empty state without a tenant", async () => {
    const wrapper = await mountPage(
      Settings,
      props({ tenant: null, organizations: [] }),
    );
    expect(wrapper.text()).toContain("Sin empresa asignada — alcance de plataforma.");
  });
});
