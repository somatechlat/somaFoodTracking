# SPDX-License-Identifier: Apache-2.0
"""Odoo outbound lab analysis writes — the frozen 12-analyte LAB contract.

Contract SOMA-INT-ODOO-001 / FR-AG-03.  The analyte catalog below is a frozen
copy of ``odoo_saas_ecuador/l10n_ec_agro/lab_codes.py`` (frozen 2026-12-08),
the shared contract between the Odoo model, the MCP tool and this bridge —
the same shared-code pattern used for crop codes.  An analyte is identified by
its frozen code only: an unknown code is rejected, never guessed or mapped.
A code's panel, unit and legal limit are properties OF THE CODE.

The THC boundary (Reforma al COIP, Disposición General Tercera, R.O.
Suplemento 127, 29-VI-2020 — "THC inferior al 1% en peso seco"; reglamento
AM 003-2025 MAG, R.O. 14-III-2025) is STRICT: cannabis/hemp is THC **below 1%**
dry weight, so a result of exactly 1% is a controlled substance.
:func:`value_conforms` therefore enforces ``value < limit`` for strict codes
(and ``value <= limit`` elsewhere) and :func:`record_lab_analysis` refuses a
non-conforming result BEFORE anything reaches the wire.  The MCP tool enforces
the same strict range since 2026-12-08 — its ``value == limit`` gap was fixed
after this bridge reported it — so both sides of the contract agree.
"""
from __future__ import annotations

import datetime
from typing import Any

from apps.odoo_bridge.client import OdooClient, OdooRejected, OdooScopeError, require_company

#: Frozen analyte codes -> {label, unit, panel, legal_max, strict_max}.
#: ``legal_max`` = documented maximum enforced by the lab gate (None = none
#: documented).  ``strict_max`` = the boundary is strictly less-than (only THC).
ANALYTE_CODES = {
    "thc": {
        "label": "Delta-9-THC (peso seco)",
        "unit": "%",
        "panel": "cannabinoides",
        "legal_max": 1.0,
        "strict_max": True,
    },
    "cbd": {
        "label": "CBD (peso seco)",
        "unit": "%",
        "panel": "cannabinoides",
        "legal_max": None,
        "strict_max": False,
    },
    "humedad": {
        "label": "Humedad",
        "unit": "%",
        "panel": "fisicoquimico",
        "legal_max": None,
        "strict_max": False,
    },
    "ph": {
        "label": "pH",
        "unit": "pH",
        "panel": "fisicoquimico",
        "legal_max": None,
        "strict_max": False,
    },
    "indice_fermentacion": {
        "label": "Índice de fermentación (abs 460/530 nm)",
        "unit": "ratio",
        "panel": "calidad",
        "legal_max": None,
        "strict_max": False,
    },
    "cut_test_defectos": {
        "label": "Defectos cut test de 300 granos (ISO 2292/2451)",
        "unit": "%",
        "panel": "calidad",
        "legal_max": None,
        "strict_max": False,
    },
    "defectos": {
        "label": "Defectos de café (muestra de 300 g, SCA)",
        "unit": "n/300g",
        "panel": "calidad",
        "legal_max": None,
        "strict_max": False,
    },
    "puntaje_sca": {
        "label": "Puntaje de taza SCA",
        "unit": "pts",
        "panel": "calidad",
        "legal_max": None,
        "strict_max": False,
    },
    "residuos": {
        "label": "Residuos de plaguicidas vs LMR",
        "unit": "mg/kg",
        "panel": "residuos",
        "legal_max": None,  # LMR depends on the destination market
        "strict_max": False,
    },
    "aflatoxinas": {
        "label": "Aflatoxinas",
        "unit": "ug/kg",
        "panel": "micotoxinas",
        "legal_max": None,
        "strict_max": False,
    },
    "metales_pesados": {
        "label": "Metales pesados",
        "unit": "mg/kg",
        "panel": "contaminantes",
        "legal_max": None,
        "strict_max": False,
    },
    "microbiologia": {
        "label": "Microbiología",
        "unit": "UFC/g",
        "panel": "microbiologia",
        "legal_max": None,
        "strict_max": False,
    },
}

#: Frozen panels.
PANELS = {
    "cannabinoides": "Cannabinoides",
    "fisicoquimico": "Fisicoquímico",
    "calidad": "Calidad de producto",
    "residuos": "Residuos de plaguicidas",
    "micotoxinas": "Micotoxinas",
    "contaminantes": "Contaminantes",
    "microbiologia": "Microbiología",
}


def normalize_analyte(raw: str | None) -> str | None:
    """The canonical code for ``raw`` (lowercase, stripped) — never a guess.

    Anything that is not a frozen code after simple case normalization is
    ``None``; no fake mapping is ever produced.
    """
    if raw is None:
        return None
    code = str(raw).strip().lower()
    return code if code in ANALYTE_CODES else None


def panel_for(code: str) -> str | None:
    """Frozen panel of a frozen analyte code (None if unknown)."""
    entry = ANALYTE_CODES.get(normalize_analyte(code) or "")
    return entry["panel"] if entry else None


def unit_for(code: str) -> str | None:
    """Canonical unit of a frozen analyte code (None if unknown)."""
    entry = ANALYTE_CODES.get(normalize_analyte(code) or "")
    return entry["unit"] if entry else None


def legal_limit_for(code: str) -> float | None:
    """Documented legal maximum of a code (None = none documented)."""
    entry = ANALYTE_CODES.get(normalize_analyte(code) or "")
    return entry["legal_max"] if entry else None


def is_strict_max(code: str) -> bool:
    """True iff the legal boundary of ``code`` is strict ``<`` (THC: 1%)."""
    entry = ANALYTE_CODES.get(normalize_analyte(code) or "")
    return bool(entry and entry["strict_max"])


def value_conforms(code: str, value: float, limit: float | None) -> bool:
    """FR-AG-03 conformity of ``value`` against ``limit`` for ``code``.

    ``limit`` of 0 or None means "no documented limit" -> conforms.  Strict
    codes (THC) conform only when ``value < limit``; every other code conforms
    when ``value <= limit``.
    """
    if limit is None or limit <= 0:
        return True
    if is_strict_max(code):
        return value < limit
    return value <= limit


def record_lab_analysis(
    client: OdooClient,
    *,
    ruc: str,
    lot_id: int,
    analyte: str,
    value: float,
    analysis_date: str,
    company_id: int | None = None,
    limit: float | None = None,
    unit: str | None = None,
    panel: str | None = None,
    loq: float | None = None,
    lab_name: str | None = None,
    lab_accreditation: str | None = None,
    coa_ref: str | None = None,
) -> dict[str, Any]:
    """Record one lab analysis on a lot (``l10n_ec.agro.analysis``).

    Mirrors the ``record_lab_analysis`` MCP tool: the analyte must be a frozen
    code, the panel a frozen panel, the date cannot be in the future and the
    lot must exist inside the RUC's company.  The legal limit of the code
    applies when the caller declares none (THC: 1%, strict boundary).
    """
    code = normalize_analyte(analyte)
    if code is None:
        known = ", ".join(sorted(ANALYTE_CODES))
        raise ValueError(f"unknown analyte: {analyte!r} (frozen LAB codes: {known})")
    if value is None:
        raise ValueError("a measured value is required")
    try:
        measured = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"value must be numeric: {value!r}") from exc

    try:
        analysis_day = datetime.date.fromisoformat(str(analysis_date)[:10])
    except ValueError as exc:
        raise ValueError(f"invalid analysis_date: {analysis_date!r} (use YYYY-MM-DD)") from exc
    if analysis_day > datetime.date.today():
        raise ValueError(f"analysis_date cannot be in the future: {analysis_day.isoformat()}")

    panel_name = (panel or "").strip() or panel_for(code) or ""
    if panel_name not in PANELS:
        known = ", ".join(sorted(PANELS))
        raise ValueError(f"unknown panel: {panel_name!r} (frozen LAB panels: {known})")
    try:
        loq_value = float(loq or 0.0)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"loq must be numeric: {loq!r}") from exc
    if loq_value < 0:
        raise ValueError("loq cannot be negative")

    limit_value = float(limit) if limit is not None else float(legal_limit_for(code) or 0.0)
    if not value_conforms(code, measured, limit_value or None):
        raise ValueError(
            f"{code} {measured} exceeds the limit {limit_value}: the FR-AG-03 gate"
            " rejects the analysis"
            + (
                " (the legal boundary is STRICT: the limit itself is already" " non-conforming)"
                if is_strict_max(code)
                else ""
            )
        )

    company = require_company(client, ruc, company_id)
    lots = client.search_read(
        "stock.lot", [("id", "=", int(lot_id))], ["id", "name", "company_id"], limit=1
    )
    if not lots:
        raise ValueError(f"lot {lot_id} does not exist")
    lot = lots[0]
    lot_company = lot.get("company_id")
    lot_company_id = (
        int(lot_company[0]) if isinstance(lot_company, (list, tuple)) and lot_company else None
    )
    if lot_company_id is not None and lot_company_id != company:
        raise OdooScopeError(
            f"lot {lot_id} belongs to company {lot_company_id}, not to the company"
            f" of RUC {ruc} (id {company}) — refusing to write across the RUC boundary"
        )

    vals: dict[str, Any] = {
        "lot_id": int(lot_id),
        "analyte": code,
        "value": measured,
        "analysis_date": analysis_day.isoformat(),
        "panel": panel_name,
    }
    unit_name = unit or unit_for(code)
    if unit_name:
        vals["unit"] = unit_name
    if limit_value > 0:
        vals["limit"] = limit_value
    if loq_value > 0:
        vals["loq"] = loq_value
    if lab_name:
        vals["lab_name"] = lab_name
    if lab_accreditation:
        vals["lab_accreditation"] = lab_accreditation
    if coa_ref:
        vals["coa_ref"] = coa_ref

    analysis_id = client.create("l10n_ec.agro.analysis", vals)
    reads = client.read(
        "l10n_ec.agro.analysis",
        [analysis_id],
        [
            "id",
            "analyte",
            "panel",
            "value",
            "unit",
            "limit",
            "loq",
            "passed",
            "analysis_date",
            "lab_name",
            "lab_accreditation",
            "coa_ref",
            "lot_id",
        ],
    )
    if not reads:
        raise OdooRejected(f"analysis {analysis_id} could not be read back")
    analysis = reads[0]
    lot_state = client.read("stock.lot", [int(lot_id)], ["l10n_ec_lab_state"])
    return {
        "status": "ok",
        "analysis_id": analysis["id"],
        "lot_id": int(lot_id),
        "lot_name": lot.get("name"),
        "analyte": analysis.get("analyte"),
        "panel": analysis.get("panel"),
        "value": analysis.get("value"),
        "unit": analysis.get("unit"),
        "limit": analysis.get("limit"),
        "loq": analysis.get("loq"),
        "passed": analysis.get("passed"),
        "analysis_date": analysis.get("analysis_date"),
        "lab_name": analysis.get("lab_name"),
        "lab_accreditation": analysis.get("lab_accreditation"),
        "coa_ref": analysis.get("coa_ref"),
        "lab_state": lot_state[0].get("l10n_ec_lab_state") if lot_state else None,
    }
