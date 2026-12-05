# SPDX-License-Identifier: Apache-2.0
"""Directory master-data admin (farms, sectors, land, people, resources)."""
from django.contrib import admin

from apps.directory.models import (
    Facility, InputStock, License, Organization, Personnel, PersonRole,
    Resource, Sector,
)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "tenant", "country", "is_active")
    list_filter = ("kind", "is_active")
    search_fields = ("name", "erp_ref")


@admin.register(Sector)
class SectorAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "organization", "parent", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "organization", "sector", "latitude",
                    "longitude", "area_hectares", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "code")


@admin.register(PersonRole)
class PersonRoleAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(Personnel)
class PersonnelAdmin(admin.ModelAdmin):
    list_display = ("full_name", "employee_code", "organization", "role",
                    "phone", "is_active")
    list_filter = ("is_active", "role")
    search_fields = ("full_name", "employee_code")


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "category", "status", "organization",
                    "facility", "is_active")
    list_filter = ("category", "status", "is_active")
    search_fields = ("name", "code")


@admin.register(InputStock)
class InputStockAdmin(admin.ModelAdmin):
    list_display = ("material", "quantity", "uom", "organization", "facility",
                    "updated_at")
    search_fields = ("material__code", "material__name")


@admin.register(License)
class LicenseAdmin(admin.ModelAdmin):
    list_display = ("number", "license_type", "organization", "jurisdiction",
                    "expires_on")
    search_fields = ("number",)
