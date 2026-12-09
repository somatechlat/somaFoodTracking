/**
 * CoreCompanies page tests (SFT-38 §5): KPI totals and the directory table
 * render the real props from apps/networkcore/console_ui._companies_props,
 * with Intl-formatted numbers/dates and localized status labels.
 */
import { describe, expect, it, vi } from "vitest";
import CoreCompanies from "../src/pages/CoreCompanies.vue";
import type { CompaniesProps } from "../src/types";
import { mountPage, sharedProps, tenantAdmin } from "./support";

vi.mock("@inertiajs/vue3", async () => {
  const { inertiaLinkStub } = await import("./support");
  return { Link: inertiaLinkStub };
});

const companiesProps: CompaniesProps = {
  totals: { companies: 2, active: 1, organizations: 3, users: 5, moduleAssignments: 2 },
  companies: [
    {
      id: "t-1",
      name: "Soma Farms",
      slug: "soma-farms",
      ruc: "1799999999001",
      organizations: 2,
      modules: ["food_tracking", "logistics"],
      users: 4,
      active: true,
      createdAt: "2026-01-15T10:30:00+00:00",
    },
    {
      id: "t-2",
      name: "Andes Fresh",
      slug: "andes-fresh",
      ruc: "",
      organizations: 1,
      modules: [],
      users: 1,
      active: false,
      createdAt: "2026-02-01T08:00:00+00:00",
    },
  ],
};

describe("CoreCompanies", () => {
  it("renders the KPI totals from the server props", async () => {
    const wrapper = await mountPage(CoreCompanies, {
      ...companiesProps,
      ...sharedProps({ user: tenantAdmin }),
    });
    const stats = wrapper.findAll(".stat");
    expect(stats).toHaveLength(5);
    const values = stats.map((stat) => stat.text());
    expect(values[0]).toContain("2"); // companies
    expect(values[1]).toContain("1"); // active
    expect(values[2]).toContain("3"); // organizations
    expect(values[3]).toContain("5"); // users
    expect(values[4]).toContain("2"); // module assignments
  });

  it("renders one row per company with RUC, modules and Intl dates", async () => {
    const wrapper = await mountPage(CoreCompanies, {
      ...companiesProps,
      ...sharedProps({ user: tenantAdmin }),
    });
    const text = wrapper.text();
    expect(text).toContain("Soma Farms");
    expect(text).toContain("1799999999001");
    expect(text).toContain("food_tracking, logistics");
    expect(text).toContain("Active");
    expect(text).toContain("Andes Fresh");
    expect(text).toContain("none"); // no module assignments on this company
    expect(text).toContain("Inactive");
    const expectedDate = new Intl.DateTimeFormat("en", { dateStyle: "medium" }).format(
      new Date("2026-01-15T10:30:00+00:00"),
    );
    expect(text).toContain(expectedDate);
  });

  it("sorts by company name through the STable column header", async () => {
    const wrapper = await mountPage(CoreCompanies, {
      ...companiesProps,
      ...sharedProps({ user: tenantAdmin }),
    });
    const rows = () => wrapper.findAll("tbody tr");
    expect(rows()[0]?.text()).toContain("Soma Farms");
    const nameSort = wrapper.findAll("thead button")[0];
    await nameSort?.trigger("click");
    expect(rows()[0]?.text()).toContain("Andes Fresh");
  });

  it("localizes the chrome and table labels for es", async () => {
    const wrapper = await mountPage(CoreCompanies, {
      ...companiesProps,
      ...sharedProps({ user: tenantAdmin, locale: "es" }),
    });
    const text = wrapper.text();
    expect(text).toContain("Empresas");
    expect(text).toContain("Activa");
    expect(text).toContain("Inactiva");
    expect(text).toContain("ninguno");
    // The tenant-admin tenant badge comes from the shared user props.
    expect(text).toContain("Soma Farms");
  });
});
