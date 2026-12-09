# ADR-SFT-009 — Platform Partition: SomaNetworkCore Kernel + Module Products, Role-Gated Consoles

**ADR ID:** ADR-SFT-009 · **Status:** Accepted · **Date:** 2026-12-08
**Deciders:** Platform Owner (Somatech.dev)
**Owner decisions:** DEC-L29, DEC-L30, DEC-L31 (`docs/34_OWNER_DECISIONS_AND_SCOPE_FREEZE.md`)
**Related:** `docs/37_SOMANETWORKCORE_AND_MODULE_PLATFORM.md` (the normative model this ADR
records), `docs/31` §8 (kernel design), SFT-32, SFT-36, `docs/34`
**Normative:** ISO/IEC/IEEE 42010:2011 (architecture decision), ISO 9001:2015 §7.5 (change
control), ISO/IEC 27001:2022 A.5.3 (segregation of duties) / A.5.15 (access control)

## Context

The platform had grown one console ("SomaFarm") in which a SYS ADMIN (platform staff, no
tenant) saw tenant screens — and could press tenant buttons he was never entitled to use. Two
live incidents on 2026-12-08 made the problem concrete: (1) a SYS ADMIN pressing **New farm**
crashed with `IntegrityError: null value in column "tenant_id"` (a UI affordance without an
entitlement check); (2) the **area registration** entry points were reachable by principals who
must never register areas. Simultaneously the product line is expanding from one vertical
(SomaFoodTracking) to many module products (SomaLogistics, SomaPOS, … — SFT-31 §8), so
"what does this company use?" needs a first-class answer and the provisioning wizard needs the
order **modules first, then per-module configuration**.

## Decision

1. **Kernel/module partition (DEC-L29).** The platform kernel is **SomaNetworkCore** (identity,
   tenancy, module assignment, Roles & Profiles, provisioning, audit) and every vertical product
   is a **module** on it (SomaFoodTracking, SomaLogistics, SomaPOS, …). SYS ADMIN signs in to
   SomaNetworkCore and performs `platform.*` actions only; tenant users sign in to their
   module consoles. One login page, routed by principal. Zero vertical logic in the kernel.
2. **Module assignment is data (DEC-L30).** A `Tenant × Module` subscription row
   (`TenantModule`) answers what a company uses; the module catalog lives in code
   (`apps/core/modules.py`) as the single source of truth. The company wizard's normative order
   is: company data → industry → **modules** → **per-module configuration** → users/profiles →
   provision. Unassigned modules are hidden from the tenant (fail-closed), and assignment is an
   audited settings change — never re-provisioning.
3. **Roles & Profiles are a global, SYS ADMIN-managed catalog (DEC-L31).** Profiles are named
   bundles of permissions from a fixed vocabulary; system profiles are seeded from code, custom
   profiles are DB rows managed in SomaNetworkCore. Enforcement is **deny-by-default** at the
   view/command layer (`apps/core/access.py` transcribes the normative matrix of SFT-37 §6);
   menus and buttons derive from the same matrix and are **hidden, never shown-disabled**. The
   SpiceDB relationship layer (SFT-31 §8.3) is the designed enforcement target; until deployed,
   code enforcement is the enforced reality and nothing stronger is claimed.
4. **Standing rulings recorded in the matrix.** Area registration is **tenant-admin-only** (R-1);
   farm creation is a **tenant-admin guided wizard** (R-2); SYS ADMIN performs **no tenant-record
   writes** (R-3); everything not explicitly allowed is denied (R-4).

## Consequences

- A SYS ADMIN can never again see or press tenant-record affordances; the crash class of
  incident above becomes structurally impossible (UI absent + server deny).
- Adding a vertical product = adding a module manifest + module screens; the kernel, the
  assignment table and the roles system are untouched (SFT-31 §8 rules hold).
- Doc ↔ code drift is a tested failure: a conformance test asserts the code matrix matches
  SFT-37 §6 row-for-row.
- Cost: role resolution moves from scattered `can_manage` checks to a central matrix — legacy
  call sites are migrated to `access.can(...)`; behaviour for farm operators is unchanged.
- Open: SpiceDB deployment (G-1), custom-profile bespoke menus (G-2), modules without shipped
  consoles remain assignable (G-3), audited support impersonation is not designed (G-4) — all
  tracked in SFT-37 §10 and `docs/34` §7.
