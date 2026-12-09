#!/usr/bin/env python3
"""Detect hardcoded user-visible strings (i18n governance gate, SFT-38 §2.3).

Every label/title/placeholder/hint/message lives ONLY in a centralized catalog
(Django gettext ``locale/`` or frontend ``src/i18n/{en,es}.json``). Inline UI
literals are forbidden. This checker reports violations per file as JSON; the
ratchet test tests/test_no_hardcoded_strings.py fails on any increase against
tests/i18n_literals_baseline.json (baseline only shrinks; target: zero).

Usage: python3 scripts/check_i18n_literals.py [--json]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {"node_modules", ".git", ".venv", "dist", "build", "locale", "migrations", "backups"}
SKIP_FILE_PARTS = (".spec.", ".test.", "i18n/", "en.json", "es.json", "baseline")

DJANGO_TAG = re.compile(r"\{%.*?%\}|\{\{.*?\}\}|\{#.*?#\}", re.DOTALL)
SCRIPT_BLOCK = re.compile(r"<script\b[^>]*>.*?</script>", re.DOTALL | re.IGNORECASE)
STYLE_BLOCK = re.compile(r"<style\b[^>]*>.*?</style>", re.DOTALL | re.IGNORECASE)
TEXT_NODE = re.compile(r">([^<>]*)<")
ATTR = re.compile(r"""\b(placeholder|title|aria-label|alt)\s*=\s*(["'])(.*?)\2""")
UI_KEY_LITERAL = re.compile(
    r"""\b(label|title|placeholder|message|text|caption|hint|heading|emptyText|empty_text)"""
    r"""\s*:\s*(['"])([^'"\n]+)\2"""
)
WORD = re.compile(r"[A-Za-zÀ-ÿ]{2,}")
KEYISH = re.compile(r"^[a-z0-9_.:\-]+$")


def _strip_tags(s: str) -> str:
    return DJANGO_TAG.sub(" ", s)


def _is_violation_text(s: str) -> bool:
    s = _strip_tags(s).strip()
    if not s or "t(" in s:
        return False
    if s.startswith(("{{", "{%", "http", "//", "window.", "document.")):
        return False
    return bool(WORD.search(s))


def scan_template(path: Path) -> list[str]:
    raw = path.read_text(encoding="utf-8")
    body = SCRIPT_BLOCK.sub(" ", raw)
    body = STYLE_BLOCK.sub(" ", body)
    hits: list[str] = []
    for m in TEXT_NODE.finditer(body):
        if _is_violation_text(m.group(1)):
            hits.append("text:" + " ".join(m.group(1).split())[:60])
    for m in ATTR.finditer(body):
        val = m.group(3)
        if "t(" in val or "{{" in val or not WORD.search(val):
            continue
        hits.append(f"attr:{m.group(1)}=" + val[:60])
    return hits


def scan_vue_ts(path: Path) -> list[str]:
    raw = path.read_text(encoding="utf-8")
    hits: list[str] = []
    tmpl = re.search(r"<template>(.*)</template>", raw, re.DOTALL)
    if tmpl:
        hits.extend(f"vue-template {h}" for h in scan_template_text(tmpl.group(1)))
    for m in UI_KEY_LITERAL.finditer(raw):
        val = m.group(3)
        if KEYISH.match(val) or "/" in val or not WORD.search(val):
            continue
        if not re.search(r"[A-Za-zÀ-ÿ]+\s+[A-Za-zÀ-ÿ]+", val):
            continue
        hits.append(f"script:{m.group(1)}=" + val[:60])
    return hits


def scan_template_text(body: str) -> list[str]:
    hits: list[str] = []
    body = STYLE_BLOCK.sub(" ", body)
    for m in TEXT_NODE.finditer(body):
        if _is_violation_text(m.group(1)):
            hits.append("text:" + " ".join(m.group(1).split())[:60])
    for m in ATTR.finditer(body):
        val = m.group(3)
        if "t(" in val or "{{" in val or not WORD.search(val):
            continue
        hits.append(f"attr:{m.group(1)}=" + val[:60])
    return hits


def iter_files():
    for pattern, scanner in (
        ("apps/**/*.html", scan_template),
        ("soma-ui/src/**/*.vue", scan_vue_ts),
        ("soma-ui/src/**/*.ts", scan_vue_ts),
        ("soma-console/src/**/*.vue", scan_vue_ts),
        ("soma-console/src/**/*.ts", scan_vue_ts),
        ("soma-pwa/src/**/*.vue", scan_vue_ts),
        ("soma-pwa/src/**/*.ts", scan_vue_ts),
        ("somafoodtracking/**/*.html", scan_template),
    ):
        for p in ROOT.glob(pattern):
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            if any(part in p.name for part in SKIP_FILE_PARTS):
                continue
            if any(s in str(p) for s in SKIP_FILE_PARTS):
                continue
            yield p, scanner


def collect() -> dict[str, int]:
    out: dict[str, int] = {}
    for path, scanner in iter_files():
        try:
            hits = scanner(path)
        except Exception as exc:  # noqa: BLE001 — a broken scan must never pass silently
            print(f"ERROR scanning {path}: {exc}", file=sys.stderr)
            out[str(path.relative_to(ROOT))] = -1
            continue
        if hits:
            out[str(path.relative_to(ROOT))] = len(hits)
    return dict(sorted(out.items()))


def main() -> int:
    counts = collect()
    if "--json" in sys.argv:
        json.dump(counts, sys.stdout, indent=2, sort_keys=True)
        print()
    else:
        total = sum(v for v in counts.values() if v > 0)
        for f, n in counts.items():
            print(f"{n:4d}  {f}")
        print(f"TOTAL: {total} hardcoded-string violations in {len(counts)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
