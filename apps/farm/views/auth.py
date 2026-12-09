# SPDX-License-Identifier: Apache-2.0
"""Session auth views for the farm console (password path; OIDC lands at P2)."""
from __future__ import annotations

from django.contrib.auth.hashers import check_password
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect

# --- session auth (password path for the console; OIDC lands at P2) ----------
from apps.core.ratelimit import (  # brute-force protection (SFT-09 §5)
    clear_login_attempts,
    login_blocked,
    record_failed_login,
)
from apps.farm.forms import LoginForm
from apps.identity.models import SomaUser
from apps.portal.console import (
    current_console_user as _current_user,
)
from apps.portal.console import (
    render_console as _render,
)


def _client_ip(request: HttpRequest) -> str:
    """Best-effort client IP: first X-Forwarded-For hop, else REMOTE_ADDR."""
    forwarded = request.headers.get("X-Forwarded-For", "")
    return forwarded.split(",")[0].strip() or (request.META.get("REMOTE_ADDR") or "")


def _login_target(user: SomaUser):
    """Route by principal after auth (DEC-L29, SFT-37 §3): SYS ADMIN lands in
    SomaNetworkCore; tenant principals land in their module console."""
    if user.is_superuser:
        return redirect("core-dashboard")
    return redirect("farm-dashboard")


def farm_login(request: HttpRequest) -> HttpResponse:
    signed_in = _current_user(request)
    if signed_in is not None:
        return _login_target(signed_in)
    form = LoginForm(request.POST or None)
    error = ""
    if request.method == "POST":
        # Brute-force protection (SFT-09 §5): lock the username+IP pair after
        # repeated failures; a successful login resets the window.
        username = (request.POST.get("username") or "").strip()
        ip = _client_ip(request)
        if login_blocked(username, ip):
            return _render(
                request,
                "farm/login.html",
                {
                    "form": form,
                    "user": None,
                    "error": "Too many failed login attempts. Try again in a few minutes.",
                },
                status=429,
            )
        if form.is_valid():
            user = SomaUser.objects.filter(
                username=form.cleaned_data["username"], is_active=True
            ).first()
            if user is not None and check_password(form.cleaned_data["password"], user.password):
                clear_login_attempts(username, ip)
                request.session.cycle_key()  # F-10: prevent session fixation
                request.session["farm_user_id"] = user.id
                return _login_target(user)
            record_failed_login(username, ip)
            error = "Invalid username or password."
    return _render(request, "farm/login.html", {"form": form, "error": error, "user": None})


def farm_logout(request: HttpRequest) -> HttpResponse:
    request.session.pop("farm_user_id", None)
    return redirect("farm-login")
