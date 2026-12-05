# SPDX-License-Identifier: Apache-2.0
"""GS1 Digital Link URI syntax parsing (REQ-8).

Implemented from the GS1 Digital Link URI Syntax standard (r i1-2-1, 2022-02-08,
`https://ref.gs1.org/standards/digital-link/uri-syntax`), the normative parts:

* Key-value pair syntax: ``/{AI}/{value}`` pairs in the URI path.  Exactly one
  primary key comes first; key qualifiers follow **in the order set for that
  key** — for a GTIN (AI 01): ``22`` (CPV) then ``10`` (batch/lot) then ``21``
  (serial).  ``/01/{gtin}/21/{ser}/10/{lot}`` is INVALID (order not preserved),
  ``/01/{gtin}/10/{lot}/21/{ser}`` is valid.
* AI 01 must be a 14-digit GTIN with a valid GS1 check digit (the standard
  requires the AI 01 value to be the full 14-digit GTIN).
* Values are drawn from the 82-character subset of ISO/IEC 646 (XCHAR); URI
  reserved characters are percent-encoded (``/`` in a lot -> ``%2F``, the
  canonical example in EPC TDS Table A-1).
* Data attributes may appear in the query string as ``AI=value`` pairs joined
  by ``&``; they do not affect batch resolution here.
* The Digital Link URI may carry an optional path qualifier before the first
  key pair — SFT mounts its resolver under ``/id/``.

Deliberately NOT implemented (documented in docs/21): the compressed Digital
Link syntax (Appendix) — it is not accepted, and the resolver answers 400 for
URIs that are not in key-value pair syntax.  Accepting a half-understood
compressed alphabet would be worse than rejecting it honestly.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, unquote

# The 82-character subset of ISO/IEC 646 used by GS1 application identifiers
# (GS1 General Specifications — the "XCHAR" set): digits, A-Z, a-z, space and
# the 20 characters below.
_XCHAR = set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
             " !\"%&'()*+,-./:;<=>?_")

# Primary GS1 identification keys accepted by this resolver (AI -> label).
PRIMARY_KEYS = {"01": "gtin"}

# Key qualifiers of the GTIN, in the mandatory order of the URI syntax.
KEY_QUALIFIERS = ("22", "10", "21")

_GTIN14 = re.compile(r"^\d{14}$")


@dataclass
class DigitalLink:
    """A parsed GS1 Digital Link URI (key-value pair syntax)."""

    gtin: str
    cpv: str | None = None
    lot: str | None = None
    serial: str | None = None
    attributes: dict[str, list[str]] = field(default_factory=dict)


class DigitalLinkSyntaxError(ValueError):
    """The URI does not conform to the GS1 Digital Link URI key-value pair syntax."""

    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail


def _validate_value(ai: str, value: str) -> None:
    limits = {"01": (14, 14), "10": (1, 20), "21": (1, 20), "22": (1, 20)}
    lo, hi = limits[ai]
    if not (lo <= len(value) <= hi):
        raise DigitalLinkSyntaxError(
            "value-length", f"AI {ai} value must be {lo}..{hi} characters")
    if any(ch not in _XCHAR for ch in value):
        raise DigitalLinkSyntaxError(
            "value-charset", f"AI {ai} value contains characters outside the GS1 XCHAR set")


def parse_digital_link(path: str, query: str = "") -> DigitalLink:
    """Parse the path (and optional query) of a GS1 Digital Link URI.

    `path` is the part of the URI after the resolver's ``/id/`` path qualifier.
    Both a still percent-encoded path (e.g. ``10/32a%2Fb`` — production servers
    that keep %2F intact) and an already decoded path (e.g. ``10/32a/b`` —
    WSGI/ASGI PATH_INFO) are handled: when a value has been decoded across
    several ``/``-separated segments, the segments are re-joined in the only way
    that lets the rest of the path parse as complete AI/value pairs.
    """
    segments = [seg for seg in path.split("/") if seg != ""]
    if len(segments) < 2:
        raise DigitalLinkSyntaxError("path", "expected /{AI}/{value} key-value pairs")
    decoded = [unquote(seg) for seg in segments]

    pairs = _parse_pairs(decoded)

    primary_ai, primary_value = pairs[0]
    if primary_ai not in PRIMARY_KEYS:
        raise DigitalLinkSyntaxError(
            "unsupported-key", f"AI {primary_ai} is not a supported primary key")
    if not _GTIN14.match(primary_value):
        raise DigitalLinkSyntaxError(
            "gtin-form", "AI 01 value must be the 14-digit GTIN (AI 01 form)")
    _validate_value(primary_ai, primary_value)
    from apps.gs1.identifiers import CheckDigitError, validate_gtin
    try:
        validate_gtin(primary_value)
    except CheckDigitError as exc:
        raise DigitalLinkSyntaxError("gtin-check-digit", str(exc))

    values: dict[str, str] = {}
    last_rank = -1
    for ai, value in pairs[1:]:
        if ai not in KEY_QUALIFIERS:
            raise DigitalLinkSyntaxError(
                "unsupported-qualifier", f"AI {ai} is not a key qualifier of the GTIN")
        if ai in values:
            raise DigitalLinkSyntaxError("qualifier-repeat", f"AI {ai} appears twice")
        rank = KEY_QUALIFIERS.index(ai)
        if rank <= last_rank:
            raise DigitalLinkSyntaxError(
                "qualifier-order",
                "key qualifiers must appear in the order 22, 10, 21")
        _validate_value(ai, value)
        values[ai] = value
        last_rank = rank

    attributes: dict[str, list[str]] = {}
    for ai, value in parse_qsl(query, keep_blank_values=True):
        attributes.setdefault(ai, []).append(value)

    return DigitalLink(
        gtin=primary_value,
        cpv=values.get("22"),
        lot=values.get("10"),
        serial=values.get("21"),
        attributes=attributes,
    )


def _parse_pairs(decoded: list[str]) -> list[tuple[str, str]]:
    """Split decoded path segments into (AI, value) pairs.

    A value may span several segments when percent-encoded separators were
    decoded into ``/`` before reaching us.  The parse is deterministic: at each
    pair boundary the value takes the shortest run of segments for which the
    remainder of the path still parses as complete AI/value pairs.
    """
    pairs: list[tuple[str, str]] = []

    def walk(index: int, acc: list[tuple[str, str]]) -> list[tuple[str, str]] | None:
        if index == len(decoded):
            return acc
        ai = decoded[index]
        if not (2 <= len(ai) <= 4) or not ai.isdigit():
            return None
        for span in range(1, len(decoded) - index):
            value = "/".join(decoded[index + 1: index + 1 + span])
            result = walk(index + 1 + span, acc + [(ai, value)])
            if result is not None:
                return result
        return None

    result = walk(0, [])
    if result is None:
        raise DigitalLinkSyntaxError("path", "path is not a sequence of AI/value pairs")
    return result
