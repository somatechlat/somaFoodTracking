/**
 * CoreWizard page tests (SFT-38 flagship screen): the multi-step company
 * provisioning wizard over the domain endpoints. The Inertia `Link` is the
 * only mock — steps, catalogs, soma-ui and the Pinia wizard store are real;
 * lookup/save talk through fetch, stubbed at the network boundary with the
 * exact handler payloads (apps/networkcore/wizard_ui.py).
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { flushPromises } from "@vue/test-utils";
import CoreWizard from "../src/pages/CoreWizard.vue";
import { emptyWizardState } from "../src/stores/wizard";
import type { CoreWizardProps, WizardOptions, WizardState } from "../src/types";
import { mountPage, sharedProps, sysadmin } from "./support";

vi.mock("@inertiajs/vue3", async () => {
  const { inertiaLinkStub } = await import("./support");
  return { Link: inertiaLinkStub };
});

const options: WizardOptions = {
  verticals: [{ key: "agriculture", name: "Agriculture & horticulture", code: "A01" }],
  crops: [
    { key: "banana", name: "Banana" },
    { key: "coffee", name: "Coffee" },
    { key: "cacao", name: "Cacao" },
    { key: "cannabis", name: "Cannabis" },
  ],
  segments: [
    { key: "hemp", thcDefault: "0.3" },
    { key: "medicinal", thcDefault: "1.0" },
    { key: "adult_use", thcDefault: "1.0" },
  ],
  licenses: [1, 2, 3, 4, 5, 6, 7].map((n) => ({
    code: `lic_${n}`,
    regulationNumber: n,
    name: `License type ${n}`,
    conditions: "",
    number: "",
    issuer: "",
    issuedOn: "",
    expiresOn: "",
  })),
  features: ["pos", "logistics", "labs", "cannabis", "market"],
  capabilities: [{ operation: "propagation_material_trade", required: ["lic_1"] }],
};

function wizardProps(state: WizardState): CoreWizardProps & ReturnType<typeof sharedProps> {
  return { state, orgId: "", options, ...sharedProps({ user: sysadmin, locale: "es" }) };
}

function mockFetch(handler: (url: string, body: Record<string, unknown>) => unknown) {
  return vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
    const payload = handler(String(input), body);
    return new Response(JSON.stringify(payload), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  });
}

afterEach(() => {
  vi.restoreAllMocks();
});

function button(wrapper: Awaited<ReturnType<typeof mountPage>>, label: string) {
  const found = wrapper.findAll("button").filter((b) => b.text() === label);
  expect(found).toHaveLength(1);
  return found[0]!;
}

async function fillCompany(wrapper: Awaited<ReturnType<typeof mountPage>>): Promise<void> {
  await wrapper.get("#wiz-ruc").setValue("1793125212001");
  await wrapper.get("#wiz-legal-name").setValue("Soma Farms S.A.");
}

describe("CoreWizard", () => {
  it("renders the hero band, stepper and first step in Spanish (default)", async () => {
    const wrapper = await mountPage(CoreWizard, wizardProps(emptyWizardState()));
    const text = wrapper.text();
    expect(text).toContain("Nueva empresa");
    expect(text).toContain("PASO 01 / 06");
    expect(text).toContain("Empresa"); // step title
    expect(wrapper.find("#wiz-ruc").exists()).toBe(true);
    expect(wrapper.find('[data-testid="wizard-hero"]').exists()).toBe(true);
  });

  it("surfaces real errors after a failed attempt and preserves state across steps", async () => {
    const wrapper = await mountPage(CoreWizard, wizardProps(emptyWizardState()));
    await button(wrapper, "Siguiente").trigger("click");
    expect(wrapper.text()).toContain("El RUC es obligatorio."); // attempted, not preemptive

    await fillCompany(wrapper);
    await button(wrapper, "Siguiente").trigger("click");
    expect(wrapper.text()).toContain("Industria"); // step 2 title
    expect(wrapper.find("#wiz-ruc").exists()).toBe(false); // step 1 left

    await button(wrapper, "Atrás").trigger("click");
    expect((wrapper.get("#wiz-ruc").element as HTMLInputElement).value).toBe("1793125212001");
  });

  it("runs the live SRI lookup and shows the verified facts", async () => {
    mockFetch((url) => {
      expect(url).toContain("/core/wizard/lookup");
      return {
        ok: true,
        status: "ok",
        detail: "verified",
        facts: [
          { key: "legalName", value: "Soma Farms S.A." },
          { key: "taxpayerStatus", value: "ACTIVO" },
        ],
        state: { ...emptyWizardState(), ruc: "1793125212001", sri_status: "ACTIVO" },
      };
    });
    const wrapper = await mountPage(CoreWizard, wizardProps(emptyWizardState()));
    await wrapper.get("#wiz-ruc").setValue("1793125212001");
    await button(wrapper, "Consultar SRI").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Verificado en vivo con el SRI");
    expect(wrapper.text()).toContain("Razón social (SRI)");
    expect(wrapper.text()).toContain("ACTIVO");
  });

  it("degrades honestly when the SRI cannot answer (nothing invented)", async () => {
    mockFetch(() => ({
      ok: true,
      status: "unavailable",
      detail: "down",
      facts: [],
      state: emptyWizardState(),
    }));
    const wrapper = await mountPage(CoreWizard, wizardProps(emptyWizardState()));
    await wrapper.get("#wiz-ruc").setValue("1793125212001");
    await button(wrapper, "Consultar SRI").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("Consulta SRI no disponible");
    expect(wrapper.text()).not.toContain("Verificado en vivo");
  });

  it("gates the cannabis segment/license form behind the cannabis crop", async () => {
    const wrapper = await mountPage(CoreWizard, wizardProps(emptyWizardState()));
    await fillCompany(wrapper);
    await button(wrapper, "Siguiente").trigger("click");
    await button(wrapper, "Siguiente").trigger("click"); // step 3: verticals

    expect(wrapper.findAll('input[id^="wiz-lic-"]')).toHaveLength(0); // hidden, not disabled
    await button(wrapper, "Cannabis").trigger("click"); // crop chip (SFilterChips)
    expect(wrapper.findAll('input[id^="wiz-lic-"]')).toHaveLength(28); // 7 AM 003-2025 types × 4
    expect(wrapper.text()).toContain("Lic. 7");
    expect(wrapper.text()).toContain("propagation_material_trade");
    await wrapper.get("#wiz-segment-hemp").setValue(true); // segment checkbox (SCheckbox)
    await button(wrapper, "Cannabis").trigger("click"); // untoggle
    expect(wrapper.findAll('input[id^="wiz-lic-"]')).toHaveLength(0);
  });

  it("walks to review, saves through the domain and shows the provision report", async () => {
    mockFetch((url) => {
      expect(url).toContain("/core/wizard/save");
      return {
        ok: true,
        report: {
          created: true,
          legalName: "Soma Farms S.A.",
          ruc: "1793125212001",
          tenant: { name: "Soma Farms", slug: "soma-farms" },
          changes: ["tenant created"],
          owner: "owner1",
          invite: { mode: "console", detail: "console fallback", to: "a@b.com", error: "" },
        },
        state: emptyWizardState(),
      };
    });
    const wrapper = await mountPage(CoreWizard, wizardProps(emptyWizardState()));
    await fillCompany(wrapper);
    for (let i = 0; i < 5; i += 1) await button(wrapper, "Siguiente").trigger("click");
    expect(wrapper.text()).toContain("Revisión y guardado");
    expect(wrapper.text()).toContain("Soma Farms S.A."); // summary

    await button(wrapper, "Guardar y aprovisionar").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("EMPRESA CREADA");
    expect(wrapper.text()).toContain("Credenciales en consola");
  });

  it("reports domain errors verbatim and never fakes success", async () => {
    mockFetch(() => ({
      ok: false,
      errors: [{ message: "cannabis is selected: at least one AM 003-2025 license type is REQUIRED" }],
    }));
    const wrapper = await mountPage(CoreWizard, wizardProps(emptyWizardState()));
    await fillCompany(wrapper);
    for (let i = 0; i < 5; i += 1) await button(wrapper, "Siguiente").trigger("click");
    await button(wrapper, "Guardar y aprovisionar").trigger("click");
    await flushPromises();
    expect(wrapper.text()).toContain("No se pudo guardar: cannabis is selected");
    expect(wrapper.text()).not.toContain("EMPRESA CREADA");
  });
});
