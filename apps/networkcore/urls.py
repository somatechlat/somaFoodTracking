# SPDX-License-Identifier: Apache-2.0
"""SomaNetworkCore routes — /core/… (SYS ADMIN console, SFT-37 §3)."""
from django.urls import path

from apps.networkcore import views

urlpatterns = [
    path("core/", views.core_dashboard, name="core-dashboard"),
    path("core/companies", views.core_companies, name="core-companies"),
    path("core/modules", views.core_modules, name="core-modules"),
    path(
        "core/companies/<str:tenant_id>/modules",
        views.core_company_modules,
        name="core-company-modules",
    ),
    path("core/roles", views.core_roles, name="core-roles"),
    path("core/roles/new", views.core_role_form, name="core-role-new"),
    path("core/roles/<str:profile_id>/edit", views.core_role_form, name="core-role-edit"),
    path("core/roles/<str:profile_id>/delete", views.core_role_delete, name="core-role-delete"),
    path("core/audit", views.core_audit, name="core-audit"),
    path("core/wizard", views.core_wizard, name="core-wizard"),
]
