/**
 * CoreOverview page tests (SFT-38 §5): the page renders the real props the
 * server sends (apps/networkcore/console_ui._overview_props) — no fixtures are
 * hidden behind mocks.
 */
import { describe, expect, it, vi } from "vitest";
import CoreOverview from "../src/pages/CoreOverview.vue";
import type { OverviewProps } from "../src/types";
import { mountPage, sharedProps, sysadmin } from "./support";

vi.mock("@inertiajs/vue3", async () => {
  const { inertiaLinkStub } = await import("./support");
  return { Link: inertiaLinkStub };
});

const overviewProps: OverviewProps = {
  companies: { total: 3, active: 2 },
  moduleAssignments: { active: 4, suspended: 1 },
  moduleUsage: [
    { key: "food_tracking", product: "SomaFoodTracking", count: 2 },
    { key: "logistics", product: "SomaLogistics", count: 0 },
  ],
  pendingProvisioning: {
    count: 1,
    companies: [{ id: "t-9", name: "Soma Farms", missing: ["organization", "modules"] }],
  },
};

describe("CoreOverview", () => {
  it("renders the overview counts from the server props", async () => {
    const wrapper = await mountPage(CoreOverview, {
      ...overviewProps,
      ...sharedProps({ user: sysadmin }),
    });
    const text = wrapper.text();
    expect(text).toContain("Platform overview");
    expect(text).toContain("SomaFoodTracking"); // module usage row (server data)
    expect(text).toContain("1 pending company"); // ICU plural, singular
    expect(text).toContain("Missing: organization, module assignments");
  });

  it("shows the empty state when every company is fully provisioned", async () => {
    const wrapper = await mountPage(CoreOverview, {
      ...overviewProps,
      pendingProvisioning: { count: 0, companies: [] },
      ...sharedProps(),
    });
    expect(wrapper.text()).toContain(
      "Every company has an organization, an owner and module assignments.",
    );
    expect(wrapper.text()).not.toContain("pending company");
  });

  it("renders the Spanish catalog when the shared locale is es", async () => {
    const wrapper = await mountPage(CoreOverview, {
      ...overviewProps,
      ...sharedProps({ locale: "es" }),
    });
    const text = wrapper.text();
    expect(text).toContain("Resumen de la plataforma");
    expect(text).toContain("1 empresa pendiente");
  });

  it("puts the language switcher and the acting user in the shell", async () => {
    const wrapper = await mountPage(CoreOverview, {
      ...overviewProps,
      ...sharedProps({ user: sysadmin }),
    });
    expect(wrapper.text()).toContain("Signed in as Ada Admin");
    expect(wrapper.text()).toContain("SYS ADMIN");
    const switcher = wrapper.get('[role="group"]');
    expect(switcher.attributes("aria-label")).toBe("Language");
  });

  it("keeps the wizard as a plain link (legacy Django page, never an Inertia visit)", async () => {
    const wrapper = await mountPage(CoreOverview, {
      ...overviewProps,
      ...sharedProps(),
    });
    expect(wrapper.find('a[href="/core/wizard"]').exists()).toBe(true);
    expect(wrapper.find('a[href="/core/console"]').exists()).toBe(true);
  });
});
