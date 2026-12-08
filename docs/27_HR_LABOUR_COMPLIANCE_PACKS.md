# 27 — HR Labour Compliance Packs (country-agnostic; Ecuador first)

**Status:** research-sourced 2026-12-07. Governs FR-SFT-127…132 (SRS §5.9 C8.9–C8.10).
**Model:** every country = a data-driven **compliance pack** (benefits, contribution rates,
contract-type rules, workday limits, tax hooks). Ecuador is the first populated pack. Any
farm/country can switch packs; Odoo is the payroll/accounting system of record only when the
farm enables it (FR-SFT-130).

> ⚠ Items marked **needs-verification** must be re-checked against the Registro Oficial before
> hard-coding. Keep the `ref` on every rule so legal updates are patchable per pack.

---

## 1. Ecuador 2026 baseline figures (verified)

| Fact | Value | Source |
|---|---|---|
| SBU (minimum wage) 2026 | **USD 482.00 / month** (2025 = 470) | AM MDT-2025-195, R.O. 187-S, 18-XII-2025 |
| Governing law | Código del Trabajo (CT) — reformed by LOJLRT 2015 (R.O. 483-3S, 20-IV-2015); LSS/IESS; LRTI+RLRTI | — |
| Income-tax exempt threshold 2026 | **USD 12,208 / year** (5%→37% progressive) | Res. SRI NAC-DGERCGC25-00000043 |
| IESS employee / employer | **9.45% / 11.15%** (+ IECE 0.5%, SECAP 0.5% → 12.15% effective) | LSS; ⚠ IECE/SECAP % verify |
| Personal-expense rebate | **18%** of lesser of actual expenses vs statutory caps; projection ÷ 11; no Jan withholding | LRTI |

---

## 2. The three engagement types (FR-SFT-127)

### A) Formal employee (indefinite-term)
- **Indefinite** = default (CT Art. 14). "Contrato a plazo fijo" was **eliminated** by LOJLRT 2015;
  temporary needs use modal contracts. ⚠ verify no 2026 re-incorporation.
- **Trial period** (Art. 15): max **90 days** (15 domestic), first indefinite contract only, once per
  pair; max 15% of workforce; trial workers still accrue IESS/décimos/vacation.
- **Written contract required** in listed cases (Art. 19) incl. technical/professional, obra cierta
  >5 SBU, eventual/ocasional/temporada, trial, group, adolescents. Content per Art. 21.
- **Registration:** SUT within 30 days (AM MDT-2017-135); **IESS aviso de entrada ≤ 15 days**.
- **Workday:** 8 h/day, ≤40 h/week (Art. 47); night 19:00–06:00 **+25%** (Art. 49);
  overtime (Art. 55) **+50%** (to 24:00) / **+100%** (24:00–06:00) / **+100% Sat/Sun**; max 4 h/day,
  12 h/week, needs written agreement + inspector auth. Hour value = monthly ÷ 240.
  Flexible regime (AM MDT-2026-059): up to 10 h/day × 5 days ≤40 h/week, registered ≤30 days.
- **Benefits:** décimo tercero (1/12 of Art. 95 remuneration; monthly or 24-Dec lump on request) ·
  décimo cuarto (1/12 SBU = $40.17/mo; regional 15-Mar/15-Aug on request) · vacation **15 days/yr**
  (+1/yr from yr 6, max +15; 24th-part payout) · **utilidades 15%** of liquid profit (10% equal +
  5% family charges; liquidate ≤31-Mar, pay ≤15-Apr) · **fondos de reserva 8.33%** from month 13.
- **IESS:** mandatory day 1; base = materia gravada (excludes décimos/utilidades/fondo/viáticos).
- **Termination:** **desahucio** 15-day worker notice (Art. 184) + **bonificación 25%/yr** of last
  month per year (Art. 185); **despido intempestivo** scale ≤3 yr = 3 months, >3 yr = 1 month/yr,
  cap 25 months, fraction-year rounds up (Art. 188); destajo base = prior-year average.
  **Acta de finiquito** registered in SUT ≤30 days (HASH) (AM MDT-2023-140).
- **Tax:** employer monthly withholding on projected income (base less 9.45% IESS; décimos exempt);
  **Formulario 107** to worker (= annual return), **RDEP** report. Employees never issue invoices.

### B) Occasional / contingent (eventual, obra o servicio determinado, temporada)
- **Eventual** (Art. 17): circumstantial/replacement/peak demand; cap **180 days/365**; **+35%**
  hourly increment; must name replaced workers. Converts to **temporada** if repeats > 2 years.
- **Ocasional** (Art. 17): emergent, not habitual activity; cap **30 days/year**; +35%.
- **Temporada** (Art. 17): cyclical; **seasonal stability** (not calling a worker = intempestivo).
- **Obra o servicio determinado** (Art. 11d, 16.1; AM MDT-2015-242): within business giro; ends on
  completion; re-hire duty lapses **6 months** after last project.
- **Eventual Discontinuo** (AM MDT-2013-0004): max 180 discontinuous days/360; once per worker;
  exceed → indefinite; IESS via jornada-parcial mechanism.
- Benefits **pro-rated to time worked** (Art. 82); fondos de reserva only after >1 continuous year.
- Same IESS (day 1, avisos per stint), same workday/overtime rules, same tax routing (payroll if
  employed; factura + 10% honorarios/100% IVA if genuinely independent — **misclassification flag**).

### C) Hourly / day labour (jornalero, a jornal, destajo)
- **Hourly employment contracts are PROHIBITED** (Mandato Constituyente 8 Art. 2, R.O. 330-S 2008).
  Valid structures: **jornada parcial permanente** (Art. 82, pay proportional, never below
  proportional minimum), **a jornal** (per-day, Art. 11b), **tarea/destajo** (per-unit/task, Art. 16),
  **eventual/ocasional** for short bursts.
- Benefits pro-rated (décimo tercero = year earnings ÷ 12; décimo cuarto = SBU ÷ 12 × months;
  vacation = 24th part; utilidades proportional; fondo 8.33% from month 13). Indivisible benefits
  paid in full (Art. 82).
- IESS mandatory per stint (aviso entrada ≤15d, salida ≤3d). Day/hour employees get a **rol de
  pagos**, never a factura; typically below the 12,208 threshold → no IR withholding.

---

## 3. Payroll ("rol de pagos") mandatory lines
- **Identity:** worker name/cédula, employer name/RUC, cargo, period, days/hours worked, pay date.
- **Earnings:** sueldo; horas suplementarias (+50%), extraordinarias (+100%), recargo nocturno (+25%);
  comisiones; destajo/tarea units; eventual uplift (+35%); vacation advance.
- **Benefits:** décimo tercero, décimo cuarto, fondos de reserva 8.33%, utilidades when paid.
- **Deductions:** IESS personal 9.45%; retención IR; loans/advances; other lawful.
- **Totals:** total ingresos, total egresos, **neto a pagar**; employer cost (11.15% + IECE + SECAP).

---

## 4. Country-agnostic compliance-pack schema (Ecuador populated)

```jsonc
{
  "compliance_pack": {
    "country": "EC", "jurisdiction": "Ecuador", "currency": "USD",
    "version": "2026.1", "effective_from": "2026-01-01",
    "sources": ["CT (RO 483-3S 2015)", "LSS/IESS", "LRTI+RLRTI", "AM MDT-2023-140", "AM MDT-2026-059"],
    "statutory_minimums": {
      "minimum_wage": { "value": 482.00, "unit": "USD", "period": "MONTH", "ref": "AM MDT-2025-195" },
      "wage_floor_rule": "PART_TIME_PROPORTIONAL"
    },
    "engagement_types": [
      { "code": "INDEFINITE", "written_contract_required": "CONDITIONAL",
        "trial_period": { "max_days": 90, "once_only": true, "max_pct_workforce": 0.15 },
        "max_duration": null, "legal_refs": ["CT 11","CT 14","CT 15"] },
      { "code": "EVENTUAL", "written_contract_required": true,
        "max_duration": { "days": 180, "window_days": 365 },
        "pay_uplift_pct_of_hour_value": 35,
        "converts_to": { "type": "TEMPORADA", "when": "repeats > 2 annual periods" },
        "legal_refs": ["CT 17"] },
      { "code": "OCASIONAL", "written_contract_required": true,
        "max_duration": { "days": 30, "window_days": 365 }, "pay_uplift_pct_of_hour_value": 35,
        "legal_refs": ["CT 17"] },
      { "code": "TEMPORADA", "seasonal_stability": true,
        "not_called_season_equals": "UNJUST_DISMISSAL", "legal_refs": ["CT 17"] },
      { "code": "OBRA_SERVICIO_DETERMINADO", "max_duration": { "until": "WORK_COMPLETED" },
        "rehire_duty_months": 6, "written_contract_required": true,
        "legal_refs": ["CT 11d","CT 16.1","AM MDT-2015-242"] },
      { "code": "EVENTUAL_DISCONTINUO", "max_duration": { "days": 180, "window_days": 360 },
        "written_contract_required": true, "once_per_worker": true, "on_exceed": "INDEFINITE",
        "legal_refs": ["AM MDT-2013-0004"] },
      { "code": "JORNADA_PARCIAL", "hourly_contract_allowed": false,
        "pay_rule": "PROPORTIONAL_TO_FULL_TIME_MIN", "benefit_rule": "PROPORTIONAL; INDIVISIBLE_PAID_FULL",
        "legal_refs": ["CT 82","MC8"] },
      { "code": "DAY_LABOUR", "remuneration_forms": ["PER_DAY","PER_UNIT","PER_TASK"],
        "overtime_base_rule": "AVERAGE_LAST_12M", "legal_refs": ["CT 11b","CT 16","CT 188"] }
    ],
    "workday": {
      "max_daily_hours": 8, "max_weekly_hours": 40,
      "night_window": { "start": "19:00", "end": "06:00", "surcharge_pct": 25 },
      "overtime": [
        { "code": "SUPLEMENTARIA_DAY", "until": "24:00", "surcharge_pct": 50, "max_daily": 4, "max_weekly": 12,
          "requires": ["WRITTEN_AGREEMENT","INSPECTOR_AUTH"] },
        { "code": "SUPLEMENTARIA_NIGHT", "window": ["24:00","06:00"], "surcharge_pct": 100 },
        { "code": "WEEKEND_HOLIDAY", "surcharge_pct": 100 },
        { "code": "PIECEWORK_OVERTIME", "surcharge_pct": [50,100], "applies_to": "UNIT_VALUE" }
      ],
      "weekly_rest": { "days": ["SAT","SUN"], "min_hours": 24 },
      "flex_regimes": [{ "code": "JORNADA_EFICIENTE", "max_daily": 10, "max_weekly": 40, "ref": "AM MDT-2026-059" }],
      "legal_refs": ["CT 47","CT 49","CT 55","CT 65"]
    },
    "benefits": [
      { "code": "DECIMO13", "formula": { "type": "RATIO", "base": "RENUMERATION_ART95", "factor": "1/12", "period": "CALENDAR_YEAR" },
        "payment": { "default": "MONTHLY", "lump_sum_date": "12-24", "lump_sum_requires": "WRITTEN_REQUEST" },
        "prorata": "TIME_WORKED", "social_security_base": false, "income_taxable": false,
        "exclusions": ["ARTISAN_OPERARIOS_APRENDICES"], "legal_refs": ["CT 111","CT 112"] },
      { "code": "DECIMO14", "formula": { "type": "RATIO", "base": "MINIMUM_WAGE", "factor": "1/12" },
        "payment": { "default": "MONTHLY", "lump_sum_dates": { "COSTA_INSULAR": "03-15", "SIERRA_AMAZONIA": "08-15" } },
        "prorata": "TIME_WORKED", "social_security_base": false, "income_taxable": false, "legal_refs": ["CT 113","CT 115"] },
      { "code": "VACACIONES", "formula": { "type": "DAYS", "days_per_year": 15, "seniority_extra": { "from_year": 6, "days_per_extra_year": 1, "max_extra": 15 },
        "payout_factor": "1/24 OF ANNUAL EARNINGS" }, "prorata_on_exit": true, "legal_refs": ["CT 69","CT 71","CT 72"] },
      { "code": "UTILIDADES", "formula": { "type": "PCT_OF_LIQUID_PROFIT", "pct": 15, "split": { "EQUAL_ALL_WORKERS": 10, "BY_FAMILY_CHARGES": 5 } },
        "prorata": "TIME_WORKED", "payment": { "liquidate_by": "03-31", "pay_within_days": 15 },
        "is_remuneration": false, "legal_refs": ["CT 97","CT 99","CT 105","CT 106"] },
      { "code": "FONDO_RESERVA", "formula": { "type": "PCT", "pct": 8.33 }, "accrual_start_month": 13,
        "social_security_base": false, "legal_refs": ["CT 196-202"] }
    ],
    "social_security": {
      "regimes": [{ "code": "SGO_PRIVATE", "employee_pct": 9.45, "employer_pct": 11.15,
        "employer_other_contributions": [{ "code": "IECE", "pct": 0.5 }, { "code": "SECAP", "pct": 0.5 }],
        "base": "MATERIA_GRAVADA",
        "base_excludes": ["DECIMO13","DECIMO14","UTILIDADES","FONDO_RESERVA","VIATICOS"],
        "enrollment": { "when": "DAY_1", "aviso_entrada_days": 15, "aviso_salida_days": 3 },
        "payment_deadline_day_of_month": 15, "legal_refs": ["LSS 73","CT 42.31"] }]
    },
    "termination": {
      "notice": [{ "by": "EMPLOYEE", "code": "DESAHUCIO", "min_days": 15, "ref": "CT 184" }],
      "severance_components": [
        { "code": "BONIFICACION_DESAHUCIO", "formula": "25% x LAST_MONTHLY_REMUN x FULL_YEARS", "ref": "CT 185" },
        { "code": "INDEMNIZACION_DESPIDO", "scale": [{ "years_to": 3, "months": 3 }, { "years_above": 3, "months_per_year": 1 }],
          "cap_months": 25, "fraction_year": "ROUND_UP", "piecework_base": "AVG_LAST_12M", "ref": "CT 188" }
      ],
      "statutory_documents": [{ "doc": "ACTA_FINIQUITO", "system": "SUT", "deadline_days": 30, "hash_required": true }]
    },
    "tax": {
      "employment_income": { "withholding": "EMPLOYER_MONTHLY_PROJECTED", "table_year": 2026,
        "exempt_threshold_annual": 12208.00,
        "base_excludes": ["PERSONAL_IESS","DECIMO13","DECIMO14","UTILIDADES","FONDO_RESERVA"],
        "personal_expense_rebate_pct": 18, "projection_divisor": 11, "no_withholding_month": "JANUARY",
        "annual_doc": "FORM_107", "employer_report": "RDEP", "ref": "Res. SRI NAC-DGERCGC25-00000043" },
      "services_withholding": { "honorarios_natural_person_pct": 10, "professional_society_pct": 5,
        "iva_honorarios_pct": 100, "ref": "Res. SRI NAC-DGERCGC26-00000009" },  // ⚠ table verify
      "payroll_document": { "name": "ROL_DE_PAGOS", "is_comprobante_de_venta": false }
    },
    "filings": [
      { "authority": "MINISTRY_OF_LABOUR", "system": "SUT", "item": "CONTRACT", "deadline_days": 30, "penalty_usd": 50 },
      { "authority": "MINISTRY_OF_LABOUR", "system": "SUT", "item": "ACTA_FINIQUITO", "deadline_days": 30, "penalty_usd": 200 },
      { "authority": "MINISTRY_OF_LABOUR", "system": "SUT", "item": "DECIMO13_FORM", "penalty_usd": 200 },
      { "authority": "MINISTRY_OF_LABOUR", "system": "SUT", "item": "DECIMO14_FORM", "penalty_usd": 200 },
      { "authority": "MINISTRY_OF_LABOUR", "system": "SUT", "item": "UTILIDADES_FORM", "penalty_usd": 200 },
      { "authority": "IESS", "system": "IESS_PORTAL", "item": "AVISO_ENTRADA", "deadline_days": 15 },
      { "authority": "IESS", "system": "IESS_PORTAL", "item": "AVISO_SALIDA", "deadline_days": 3 },
      { "authority": "IESS", "system": "IESS_PORTAL", "item": "PLANILLA", "deadline_day_of_month": 15 },
      { "authority": "SRI", "system": "SRI", "item": ["F103_RETENCIONES","ATS","RDEP","F107_TO_WORKERS"] }
    ],
    "penalty_index": { "currency": "USD", "max_accumulation_sbu": 20, "recidivism_multiplier": 2 }
  }
}
```

**Design note:** every monetary/percentage rule carries `formula + base + period + prorata + legal_refs`;
benefits are **data, not code**; engagement types declare caps/uplifts/conversion triggers; withhold-vs-payroll
is a routing decision (`payroll_document` vs `comprobante_de_venta`). A country without décimos simply has
no `DECIMO13` entry. This is how the same engine serves any country.

---

## 5. Needs-verification list (do NOT hard-code without checking Registro Oficial)
1. 2026 flexible-workday AM number: **MDT-2026-059** (official PDF) vs MDT-2026-046 (press).
2. Whether "contrato a plazo fijo" was re-incorporated by any 2025–2026 law.
3. IECE/SECAP % (0.5+0.5 vs IECE 0.05) and Seguro de Riesgos del Trabajo rate table.
4. Jornada-parcial floor (20 h/week?) and the "contrato emergente" norm.
5. Acta de finiquito SUT deadline: 30 vs 15 days.
6. Daily-proration formula for décimo cuarto for jornaleros.
7. Seguro Campesino / agricultural special IESS regimes; construction fondo-from-day-one basis.
8. Maternity (12 wk) / paternity (15 d?) / lactation exact entitlements (CT Arts. 152, 155).
9. SRI retention table exact % per código (303/304/307…) — sources conflict.
10. Minimum contribution base of 1 SBU for part-time/occasional IESS.
11. CT Art. 20 ("not registered at Ministry") vs SUT 30-day duty — implement SUT duty, document chain.
12. Payroll discount caps and 3-year prescription article.
13. Pending bill (Dec 2026) to subject décimos to IESS — monitor.

## Sources
CT articles (VemoraLink consolidated corpus + derechoecuador.com) · AM MDT-2017-135, MDT-2023-140,
MDT-2025-053, MDT-2026-059 · SUT (sut.trabajo.gob.ec) · IESS · SRI Form 107 instructive + Res.
NAC-DGERCGC25-00000043 / NAC-DGERCGC26-00000009 · AM MDT-2025-195 (SBU 2026).
