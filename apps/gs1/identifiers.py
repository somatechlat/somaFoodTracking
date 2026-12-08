# SPDX-License-Identifier: Apache-2.0
"""GS1 identifier mathematics and EPC URI construction (REQ-6 / REQ-7).

Every rule here is taken from the ratified GS1 specifications — nothing is
invented:

* Check digit  — GS1 General Specifications; the normative formula is restated
  in EPC TDS 2.3 §7.18: ``d14 = (10 - ((3*(d1+d3+...) + (d2+d4+...)) mod 10)) mod 10``
  over the data digits, odd positions (from the left) weighted 3.  The same
  mod-10 algorithm covers GTIN-8/12/13/14, GLN (13) and SSCC (18).
* LGTIN       — EPC TDS 2.3 §6.4.1 / §7.18:
  ``urn:epc:class:lgtin:CompanyPrefix.ItemRefAndIndicator.Lot`` — the EPC Class
  URI for the combination **GTIN + Batch/Lot (AI 01 + AI 10)**.  The
  ``ItemRefAndIndicator`` component is the GTIN indicator digit (d1) followed by
  the remaining item reference digits.  The GTIN check digit is not included.
* SGTIN       — EPC TDS 2.3 §6.3.1 (``urn:epc:id:sgtin:``) identifies ONE
  serialised instance (GTIN + serial).  SFT lots carry batch/lot numbers, not
  serial numbers, so SGTINs are NEVER fabricated from lot numbers; LGTIN is the
  correct construct (TDS §7.18 is literally titled "GTIN + batch/lot (LGTIN)").
* SGLN        — EPC TDS 2.3 §6.3.4: ``urn:epc:id:sgln:CompanyPrefix.LocationReference.Extension``;
  the pure identity of the GLN itself uses extension ``0``.
* PGLN        — EPC TDS 2.3 §6.3.15: ``urn:epc:id:pgln:CompanyPrefix.PartyReference``.
* User vocabulary fallback — CBV 2.0 §8.1.4 (HTTP/HTTPS URL form).  The form
  ``urn:epcglobal:userwt:`` does NOT exist in EPCIS 2.0, CBV 2.0 or TDS 2.3
  (verified against the ratified documents); CBV §8.1.3/§8.1.4 define the
  allowed fallbacks (private IANA-registered URN or HTTP/HTTPS URL), so the
  HTTPS URL form is used for lots without a registered GTIN.
* Percent-escaping of URI components — EPC TDS Table A-1: characters that are
  not legal in a URI component are replaced by percent-escape triplets
  (e.g. ``/`` -> ``%2F``).  Escaping everything outside the RFC 3986 unreserved
  set is always permitted and round-trips losslessly.
"""
from __future__ import annotations

import re
from urllib.parse import quote, unquote

# Base for CBV 2.0 §8.1.4 HTTPS user-vocabulary identifiers.  somatech.dev is
# the operating domain of this platform (see README / NOTICE).
SFT_ID_BASE = "https://somafoodtracking.somatech.dev"

_GTIN_RE = re.compile(r"^\d{8}$|^\d{12}$|^\d{13}$|^\d{14}$")
_GLN_RE = re.compile(r"^\d{13}$")
_SSCC_RE = re.compile(r"^\d{18}$")


class CheckDigitError(ValueError):
    """A GS1 key does not carry a valid GS1 mod-10 check digit."""


def gs1_check_digit(data: str) -> str:
    """Return the GS1 mod-10 check digit for a string of data digits.

    Weights 3/1 alternate from the rightmost data digit (weight 3), per the
    GS1 General Specifications / EPC TDS 2.3 §7.18.
    """
    if not data or not data.isdigit():
        raise ValueError("check-digit input must be a non-empty digit string")
    total = 0
    for i, ch in enumerate(reversed(data)):
        total += int(ch) * (3 if i % 2 == 0 else 1)
    return str((10 - total % 10) % 10)


def has_valid_check_digit(value: str, length: int | None = None) -> bool:
    """True when `value` is all digits, of `length` (if given), with a valid check digit."""
    if not value.isdigit():
        return False
    if length is not None and len(value) != length:
        return False
    return value[-1] == gs1_check_digit(value[:-1])


def validate_gtin(value: str) -> str:
    """Validate a GTIN-8/12/13/14 (AI 01) including its check digit. Returns it unchanged."""
    if not _GTIN_RE.match(value or ""):
        raise CheckDigitError("GTIN must be 8, 12, 13 or 14 digits")
    if value[-1] != gs1_check_digit(value[:-1]):
        raise CheckDigitError("GTIN check digit is invalid")
    return value


def validate_gln(value: str) -> str:
    """Validate a GLN (13 digits, AI 414) including its check digit. Returns it unchanged."""
    if not _GLN_RE.match(value or ""):
        raise CheckDigitError("GLN must be 13 digits")
    if value[-1] != gs1_check_digit(value[:-1]):
        raise CheckDigitError("GLN check digit is invalid")
    return value


def validate_sscc(value: str) -> str:
    """Validate an SSCC (18 digits, AI 00) including its check digit. Returns it unchanged."""
    if not _SSCC_RE.match(value or ""):
        raise CheckDigitError("SSCC must be 18 digits")
    if value[-1] != gs1_check_digit(value[:-1]):
        raise CheckDigitError("SSCC check digit is invalid")
    return value


def to_gtin14(value: str) -> str:
    """Normalise any valid GTIN-8/12/13/14 to the 14-digit AI 01 form (left zero-fill)."""
    validate_gtin(value)
    return value.zfill(14)


def gtin_item_ref_and_indicator(gtin14: str, company_prefix: str) -> str:
    """ItemRefAndIndicator component of an SGTIN/LGTIN URI (EPC TDS §6.3.1 / §7.18).

    ``gtin14`` is d1..d14 (14 digits).  With L = len(company_prefix) the URI
    components are ``CompanyPrefix = d2..d(L+1)`` and
    ``ItemRefAndIndicator = d1 + d(L+2)..d13`` (indicator digit FIRST).  The
    check digit d14 is not included.
    """
    gtin14 = to_gtin14(gtin14)
    if not company_prefix.isdigit():
        raise ValueError("company prefix must be numeric")
    if not gtin14[1:].startswith(company_prefix):
        raise ValueError("company prefix is not a prefix of the GTIN item reference")
    body = gtin14[:-1]  # d1..d13
    item_ref = body[0] + body[1 + len(company_prefix) :]
    return item_ref


def epc_escape(component: str) -> str:
    """Percent-escape one EPC URI component (EPC TDS Table A-1).

    Characters outside the RFC 3986 unreserved set are replaced by escape
    triplets (e.g. ``/`` -> ``%2F``); this is always permitted by Table A-1 and
    round-trips through :func:`epc_unescape`.
    """
    return quote(component, safe="")


def epc_unescape(component: str) -> str:
    return unquote(component)


def lgtin_uri(gtin14: str, company_prefix: str, lot: str) -> str:
    """EPC Class URI for GTIN + Batch/Lot — EPC TDS 2.3 §6.4.1 / §7.18."""
    item_ref = gtin_item_ref_and_indicator(gtin14, company_prefix)
    return f"urn:epc:class:lgtin:{company_prefix}.{item_ref}.{epc_escape(lot)}"


def sgln_uri(gln: str, company_prefix: str, extension: str = "") -> str:
    """SGLN pure identity URI — EPC TDS 2.3 §6.3.4.

    ``extension`` is the GLN extension component (AI 254); the pure identity of
    the GLN itself uses the default extension ``0``.
    """
    validate_gln(gln)
    if not company_prefix.isdigit() or not gln.startswith(company_prefix):
        raise ValueError("company prefix is not a prefix of the GLN")
    loc_ref = gln[len(company_prefix) : -1]  # drop the check digit
    ext = extension or "0"
    return f"urn:epc:id:sgln:{company_prefix}.{loc_ref}.{epc_escape(ext)}"


def pgln_uri(gln: str, company_prefix: str) -> str:
    """PGLN pure identity URI — EPC TDS 2.3 §6.3.15."""
    validate_gln(gln)
    if not company_prefix.isdigit() or not gln.startswith(company_prefix):
        raise ValueError("company prefix is not a prefix of the GLN")
    party_ref = gln[len(company_prefix) : -1]
    return f"urn:epc:id:pgln:{company_prefix}.{party_ref}"


def user_object_uri(lot_ref: str) -> str:
    """User-vocabulary identifier for a lot without a registered GTIN.

    CBV 2.0 §8.1.4 HTTP/HTTPS URL form (the only fallback that requires nothing
    beyond the somatech.dev domain).  Note: ``urn:epcglobal:userwt:...`` is not
    a defined GS1 form and is deliberately not used.
    """
    return f"{SFT_ID_BASE}/lots/{quote(lot_ref, safe='')}"


def user_event_uri(event_id: str) -> str:
    """User-vocabulary event identifier (CBV 2.0 §8.8/§8.9 HTTPS URL form)."""
    return f"{SFT_ID_BASE}/events/{quote(event_id, safe='')}"


def user_facility_uri(facility_id: str) -> str:
    """User-vocabulary location identifier (CBV 2.0 §8.1.4 / §8.4)."""
    return f"{SFT_ID_BASE}/facilities/{quote(facility_id, safe='')}"


def user_organization_uri(organization_id: str) -> str:
    """User-vocabulary party identifier (CBV 2.0 §8.1.4 / §8.7)."""
    return f"{SFT_ID_BASE}/organizations/{quote(organization_id, safe='')}"
