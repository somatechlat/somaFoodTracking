# SPDX-License-Identifier: Apache-2.0
"""Vite asset tag for the Inertia root template (SFT-38 §1).

``{% load sft_vite %}{% sft_vite "src/main.ts" %}`` emits the script (and
stylesheet) tags for one Vite entry of the soma-console build:

* development (``DEBUG``): a module script pointing at the Vite dev server
  (HMR), topology configurable via ``SOMA_VITE_DEV_URL``;
* production: the hashed entry chunk + its CSS from the soma-console build
  manifest (``SOMA_VITE_MANIFEST``), served under ``STATIC_URL/soma-console/``.

A missing manifest or entry fails closed (ImproperlyConfigured) — the app shell
is never rendered without its assets; deploy builds soma-console before the
Django process starts (see the SFT-38 cutover notes).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from django import template
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.templatetags.static import static
from django.utils.html import format_html, format_html_join
from django.utils.safestring import SafeString

register = template.Library()


def _manifest() -> dict[str, Any]:
    path = Path(settings.SOMA_VITE_MANIFEST)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ImproperlyConfigured(
            f"soma-console build manifest not found at {path} — run `npm run build` in soma-console"
        ) from exc
    except json.JSONDecodeError as exc:
        raise ImproperlyConfigured(f"invalid soma-console build manifest at {path}") from exc
    if not isinstance(data, dict):
        raise ImproperlyConfigured(f"unexpected soma-console build manifest at {path}")
    return data


@register.simple_tag
def sft_vite(entry: str) -> SafeString:
    """Script + stylesheet tags for one Vite entry (e.g. ``"src/main.ts"``)."""
    if settings.SOMA_VITE_DEV:
        return format_html(
            '<script type="module" src="{}/{}"></script>',
            settings.SOMA_VITE_DEV_URL,
            entry.lstrip("/"),
        )
    chunk = _manifest().get(entry)
    if not isinstance(chunk, dict) or not isinstance(chunk.get("file"), str):
        raise ImproperlyConfigured(f"entry {entry!r} missing from soma-console build manifest")
    links = format_html_join(
        "\n",
        '<link rel="stylesheet" href="{}">',
        ((static(f"soma-console/{css}"),) for css in chunk.get("css", [])),
    )
    script = format_html(
        '<script type="module" src="{}"></script>', static(f"soma-console/{chunk['file']}")
    )
    return format_html("{}\n{}", links, script)
