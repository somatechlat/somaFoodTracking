# SPDX-License-Identifier: Apache-2.0
"""Ecuadorian identification validation + live SRI taxpayer lookup (FR-SFT-115).

Checksum formulas are the official SRI ones, exactly as python-stdnum
implements them (``stdnum.ec.ci`` mod-10; ``stdnum.ec.ruc`` mod-11 dispatch on
the third digit) — replicated in pure stdlib so no dependency is added. The
equivalence proof to stdnum lives in the Odoo MCP server of this project
(odoo_saas_ecuador/mcp_server/test_server.py, Apache-2.0).

The LIVE consult goes through Odoo's registered SRI service
(``l10n_ec.sri.ruc.service.consultar_ruc`` / ``consultar_cedula``) over
XML-RPC — the same registered system the ERP uses (SFT-24 §A6). Every failure
raises :class:`SriUnavailable`; taxpayer data is NEVER fabricated (the fields
stay empty and the caller is told why).
"""
from __future__ import annotations

import re
import xmlrpc.client
from dataclasses import dataclass, field
from http.client import HTTPConnection

# --- identification validation (official SRI formulas) ----------------------

_SPECIAL_PROVINCES = ("30", "50")  # non-geographic codes stdnum accepts
_ID_RE = re.compile(r"^\d{10,13}$")
_PASSPORT_RE = re.compile(r"^[A-Za-z0-9\-]{1,20}$")


def _province_ok(first_two: str) -> bool:
    return "01" <= first_two <= "24" or first_two in _SPECIAL_PROVINCES


def _mod10_ok(number: str) -> bool:
    """stdnum.ec.ci checksum: 10 digits, valid province, third <= 6, mod-10 == 0."""
    if not (number.isdigit() and len(number) == 10):
        return False
    if not _province_ok(number[:2]) or number[2] > "6":
        return False
    total = 0
    for i, n in enumerate(number):
        p = (2, 1)[i % 2] * int(n)  # alternating weights 2,1,2,1,...
        total += p - 9 if p > 9 else p
    return total % 10 == 0


def _sum_mod11(number: str, weights: tuple[int, ...]) -> int:
    """stdnum.ec.ruc checksum: weighted sum modulo 11 (valid when == 0)."""
    return sum(w * int(n) for w, n in zip(weights, number)) % 11


def _ruc_ok(number: str) -> bool:
    """stdnum.ec.ruc: dispatch on the third digit (natural 0-5 / público 6 /
    jurídica 9; 7 and 8 are invalid)."""
    if not (number.isdigit() and len(number) == 13 and _province_ok(number[:2])):
        return False
    third = number[2]
    if third < "6":  # persona natural
        return number[-3:] != "000" and _mod10_ok(number[:10])
    if third == "6":  # sector público (natural fallback as stdnum does)
        if number[-4:] != "0000" and _sum_mod11(number[:9], (3, 2, 7, 6, 5, 4, 3, 2, 1)) == 0:
            return True
        return number[-3:] != "000" and _mod10_ok(number[:10])
    if third == "9":  # persona jurídica
        return number[-3:] != "000" and _sum_mod11(number[:10], (4, 3, 2, 7, 6, 5, 4, 3, 2, 1)) == 0
    return False


@dataclass(frozen=True)
class IdentificationValidation:
    """Outcome of the structural + checksum validation of one identification."""

    raw: str
    digits: str
    id_type: str | None  # "cedula" | "ruc" | "pasaporte" | None
    valid: bool
    checksum_ok: bool | None
    errors: tuple[str, ...] = field(default_factory=tuple)


def validate_identification(vat: str) -> IdentificationValidation:
    """Validate an Ecuadorian cédula (10 digits, mod-10) or RUC (13 digits,
    mod-11). Passport-style identifiers validate structurally only."""
    raw = (vat or "").strip()
    if not raw:
        return IdentificationValidation(raw, "", None, False, False, ("empty identification",))
    digits = raw.replace(" ", "")
    if not _ID_RE.match(digits):
        if digits.isdigit():
            return IdentificationValidation(
                raw,
                digits,
                None,
                False,
                False,
                ("must be a cédula (10 digits) or a RUC (13 digits)",),
            )
        if _PASSPORT_RE.match(raw):
            return IdentificationValidation(raw, raw, "pasaporte", True, None, ())
        return IdentificationValidation(raw, digits, None, False, False, ("invalid format",))
    if len(digits) == 10:
        ok = _mod10_ok(digits)
        return IdentificationValidation(
            raw, digits, "cedula", ok, ok, () if ok else ("invalid mod-10 check digit",)
        )
    ok = _ruc_ok(digits)
    return IdentificationValidation(
        raw,
        digits,
        "ruc",
        ok,
        ok,
        () if ok else ("invalid RUC check digit (mod-11 / mod-10)",),
    )


def classify_ruc(ruc: str) -> str | None:
    """``natural`` / ``juridica`` / ``publico`` from the RUC's third digit."""
    if not (isinstance(ruc, str) and ruc.isdigit() and len(ruc) == 13):
        return None
    third = int(ruc[2])
    if third <= 5:
        return "natural"
    if third == 6:
        return "publico"
    if third == 9:
        return "juridica"
    return None


# --- live SRI lookup through Odoo (l10n_ec.sri.ruc.service) -----------------


class SriLookupError(ValueError):
    """The identification itself is invalid — the SRI must not be consulted."""


class SriUnavailable(RuntimeError):
    """The live SRI consult could not be performed (Odoo down/misconfigured,
    SRI refused). The caller gets NO taxpayer data — never a fabricated one."""


@dataclass(frozen=True)
class TaxpayerInfo:
    """Live-verified taxpayer facts, mapped 1:1 from the SRI payload."""

    vat: str
    id_type: str | None
    legal_name: str
    estado: str
    tipo_contribuyente: str
    regimen: str
    actividad_economica: str
    obligado_contabilidad: bool
    direccion: str
    source: str = "sri:l10n_ec.sri.ruc.service"


class _TimeoutTransport(xmlrpc.client.Transport):
    def __init__(self, timeout: float):
        super().__init__()
        self._timeout = timeout

    def make_connection(self, host):  # type: ignore[override]
        # Same shape as Transport's cache: (host, connection) — close() relies
        # on the tuple layout. The connection carries our explicit timeout.
        self._connection = (host, HTTPConnection(str(host), timeout=self._timeout))
        return self._connection[1]


def _consult_rpc(url: str, db: str, user: str, password: str, vat: str) -> dict:
    """Authenticate over ``common.login``, then one execute_kw against the
    registered SRI service model — the exact Odoo XML-RPC wire protocol."""
    model = "l10n_ec.sri.ruc.service"
    method = "consultar_ruc" if len(vat) == 13 else "consultar_cedula"
    base = url.rstrip("/")
    common = xmlrpc.client.ServerProxy(
        f"{base}/xmlrpc/2/common",
        allow_none=True,
        transport=_TimeoutTransport(timeout=10.0),
    )
    uid = common.login(db, user, password)
    if not uid:
        raise SriUnavailable("SRI consult failed: Odoo authentication rejected")
    proxy = xmlrpc.client.ServerProxy(
        f"{base}/xmlrpc/2/object",
        allow_none=True,
        transport=_TimeoutTransport(timeout=10.0),
    )
    result = proxy.execute_kw(db, uid, password, model, method, [vat], {})
    if not isinstance(result, dict) or not result.get("success"):
        message = result.get("error") if isinstance(result, dict) else "invalid SRI response"
        raise SriUnavailable(f"SRI consult failed: {message}")
    data = result.get("data")
    if not isinstance(data, dict):
        raise SriUnavailable("SRI consult returned no data")
    return data


def lookup_taxpayer(vat: str, secrets: dict | None = None) -> TaxpayerInfo:
    """Validate locally, then consult the SRI live through Odoo.

    ``secrets`` defaults to ``django.conf.settings.SECRETS`` (the ``ODOO``
    block: URL / DB / USER / PASSWORD). Raises :class:`SriLookupError` for an
    invalid identification and :class:`SriUnavailable` when the live consult
    cannot be performed — the caller must treat that as "unknown", never as
    empty-but-verified."""
    if secrets is None:
        from django.conf import settings

        secrets = getattr(settings, "SECRETS", {})
    validation = validate_identification(vat)
    if not validation.valid or validation.id_type not in ("ruc", "cedula"):
        raise SriLookupError("; ".join(validation.errors) or "invalid identification")
    cfg = (secrets or {}).get("ODOO") or {}
    url = str(cfg.get("URL") or "")
    db = str(cfg.get("DB") or "")
    user = str(cfg.get("USER") or "")
    password = str(cfg.get("PASSWORD") or "")
    if not all((url, db, user, password)):
        raise SriUnavailable(
            "Odoo connection is not configured (secrets.json ODOO block) — SRI lookup disabled"
        )
    try:
        data = _consult_rpc(url, db, user, password, validation.digits)
    except SriUnavailable:
        raise
    except Exception as exc:  # transport / XML-RPC / auth failures
        raise SriUnavailable(f"SRI consult unreachable: {exc}") from exc
    return TaxpayerInfo(
        vat=validation.digits,
        id_type=validation.id_type,
        legal_name=str(data.get("razon_social") or ""),
        estado=str(data.get("estado") or ""),
        tipo_contribuyente=str(data.get("tipo_contribuyente") or ""),
        regimen=str(data.get("regimen") or ""),
        actividad_economica=str(data.get("actividad_economica") or ""),
        obligado_contabilidad=bool(data.get("obligado_contabilidad")),
        direccion=str(data.get("direccion") or ""),
    )
