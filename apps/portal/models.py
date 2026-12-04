# SPDX-License-Identifier: Apache-2.0
"""Portal & branding (FR-SFT-11..16, ADR-SFT-005).

`BrandingConfig` is the single source of personalization for **every** client
platform (Flutter Android/iOS/web, portal pages): tenant name, design tokens,
locales and feature flags as data — never code.
"""
from __future__ import annotations

from django.db import models

from apps.core.models import Tenant
from apps.core.ulids import prefixed_id


def _gen_brd_id() -> str:
    return prefixed_id("brd")

def _default_locales() -> list:
    return ["en", "es"]


def _default_feature_flags() -> dict:
    return dict(DEFAULT_FEATURE_FLAGS)


DEFAULT_FEATURE_FLAGS = {
    "scan": True,               # QR / digital-link resolution
    "journey": True,            # consumer product journey
    "capture": True,            # field/process event capture
    "recall": False,
    "compliance": False,
    "sustainability": False,
    "trust": False,
    "analytics_scans": False,   # consumer scan analytics are OPT-IN per tenant (FR-SFT-15)
    "cannabis_overlay": False,  # OpenTHC-style overlay for cannabis tenants (SFT-06 §6)
}


class BrandingConfig(models.Model):
    """Tenant design tokens + feature flags — consumed by the Flutter theme engine
    and the web portal (CSS variables). One row per tenant, one source for all platforms."""

    id = models.CharField(primary_key=True, max_length=40, default=_gen_brd_id, editable=False)
    tenant = models.OneToOneField(Tenant, on_delete=models.CASCADE, related_name="branding")
    app_name = models.CharField(max_length=100, default="SomaFoodTracking")
    tagline = models.CharField(max_length=200, blank=True)
    logo_url = models.URLField(blank=True)

    # Design tokens (Soma brand system — yachaq.ai / somatech.dev palette)
    primary_color = models.CharField(max_length=7, default="#FF4D00")
    secondary_color = models.CharField(max_length=7, default="#1F1F1F")
    accent_color = models.CharField(max_length=7, default="#FF4D00")
    background_color = models.CharField(max_length=7, default="#FAFAFA")
    surface_color = models.CharField(max_length=7, default="#FFFFFF")
    text_color = models.CharField(max_length=7, default="#121212")
    font_family = models.CharField(max_length=60, default="Inter")
    heading_font_family = models.CharField(max_length=60, default="Geist")

    # Dark theme tokens (dark-first Soma look: near-black + orange)
    dark_background_color = models.CharField(max_length=7, default="#0A0A0A")
    dark_surface_color = models.CharField(max_length=7, default="#121212")
    dark_text_color = models.CharField(max_length=7, default="#F5F5F5")

    # Localization
    default_locale = models.CharField(max_length=10, default="en")
    supported_locales = models.JSONField(default=_default_locales)

    # Feature gates (data, not code — ADR-SFT-005 §2.2)
    feature_flags = models.JSONField(default=_default_feature_flags)

    contact_url = models.URLField(blank=True)
    privacy_url = models.URLField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Branding of {self.tenant.slug}"

    def merged_flags(self) -> dict:
        flags = dict(DEFAULT_FEATURE_FLAGS)
        flags.update(self.feature_flags or {})
        return flags

    def tokens(self) -> dict:
        """The personalization document consumed by every platform (incl. dark theme)."""
        return {
            "tenant": self.tenant.slug,
            "app_name": self.app_name,
            "tagline": self.tagline,
            "logo_url": self.logo_url,
            "design_tokens": {
                "primary": self.primary_color,
                "secondary": self.secondary_color,
                "accent": self.accent_color,
                "background": self.background_color,
                "surface": self.surface_color,
                "text": self.text_color,
                "font_family": self.font_family,
                "heading_font_family": self.heading_font_family,
                "dark": {
                    "background": self.dark_background_color,
                    "surface": self.dark_surface_color,
                    "text": self.dark_text_color,
                },
            },
            "i18n": {
                "default_locale": self.default_locale,
                "supported_locales": self.supported_locales,
            },
            "feature_flags": self.merged_flags(),
            "links": {"contact": self.contact_url, "privacy": self.privacy_url},
            "version": str(self.updated_at.timestamp()),
        }
