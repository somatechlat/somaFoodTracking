# SPDX-License-Identifier: Apache-2.0
"""Admin registration for the GS1 identifier models (REQ-6 "stored and displayed")."""
from django.contrib import admin

from apps.gs1.models import Gln, Gtin, Sscc


@admin.register(Gtin)
class GtinAdmin(admin.ModelAdmin):
    list_display = ("gtin", "product_name", "company_prefix", "count_ai37", "measure_uom", "tenant")
    list_filter = ("tenant",)
    search_fields = ("gtin", "product_name")
    readonly_fields = ("created_at",)


@admin.register(Gln)
class GlnAdmin(admin.ModelAdmin):
    list_display = (
        "gln",
        "name",
        "extension",
        "company_prefix",
        "facility",
        "organization",
        "tenant",
    )
    list_filter = ("tenant",)
    search_fields = ("gln", "name")
    readonly_fields = ("created_at",)


@admin.register(Sscc)
class SsccAdmin(admin.ModelAdmin):
    list_display = ("sscc", "status", "tenant")
    list_filter = ("tenant", "status")
    search_fields = ("sscc",)
    filter_horizontal = ("lots",)
    readonly_fields = ("created_at",)
