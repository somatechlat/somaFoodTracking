# SPDX-License-Identifier: Apache-2.0
"""SomaNetworkCore routes — /core/… (SYS ADMIN console, SFT-37 §3)."""
from django.urls import path

from apps.networkcore import console_ui, settings_ui, views, wizard_ui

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
    # SFT-38: the company wizard is the Inertia/Vue console page (flagship). The
    # legacy Django view (views.core_wizard) + template stay untouched as the
    # fallback until parity; the route name is unchanged so every link works.
    path("core/wizard", wizard_ui.core_wizard, name="core-wizard"),
    path("core/wizard/lookup", wizard_ui.core_wizard_lookup, name="core-wizard-lookup"),
    path("core/wizard/save", wizard_ui.core_wizard_save, name="core-wizard-save"),
    # Inertia console pages (SFT-38 §1/§4, WAVE 3): the soma-console Vue pages
    # served over the Inertia protocol, beside the template views. At the sft-web
    # cutover they take over `core/` and `core/companies` (the template views are
    # deleted at parity per page).
    path("core/console", console_ui.console_overview, name="core-ui-overview"),
    path("core/console/companies", console_ui.console_companies, name="core-ui-companies"),
    # Settings area (REQ-UI-05): profile, language, theme, password (JSON
    # writes) and read-only tenant info — the acting user's OWN settings only.
    path("core/console/settings", settings_ui.console_settings, name="core-ui-settings"),
    path(
        "core/console/settings/profile",
        settings_ui.console_settings_profile,
        name="core-ui-settings-profile",
    ),
    path(
        "core/console/settings/password",
        settings_ui.console_settings_password,
        name="core-ui-settings-password",
    ),
]
