# SPDX-License-Identifier: Apache-2.0
"""Agent settings console screen (DEC-L28).

Shows the signed-in user's single persistent SOMA AI chat window and carries
the **"Clear chat history"** button — the ONLY way that chat is ever cleared.
Everything else reuses the window turn after turn.
"""
from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect

from apps.ai import service
from apps.ai.adapters import AgentUnavailable
from apps.ai.models import AIChatSession
from apps.portal.console import current_console_user, render_console

_OUTCOME_TEXT = {
    "deleted": ("ok", "Chat history cleared — your next message starts a fresh conversation."),
    "closed_remote_pending": (
        "honest",
        (
            "Chat history cleared. The agent-side deletion is pending and will complete "
            "automatically as soon as the agent is reachable again."
        ),
    ),
    "no_conversation": ("soft", "There is no chat history to clear."),
}


def agent_settings(request: HttpRequest) -> HttpResponse:
    user = current_console_user(request)
    if user is None:
        return redirect("farm-login")
    tenant = user.tenant
    if tenant is None:
        return render_console(
            request,
            "ai/agent_settings.html",
            {
                "user": user,
                "session": None,
                "outcome": "",
                "error": "This user has no company linked, so no SOMA AI chat exists for it.",
            },
        )
    actor = user.username
    outcome = ""
    if request.method == "POST":
        # The "Clear chat history" button — the one and only reset path.
        try:
            result = service.reset_session(tenant, actor=actor)
        except AgentUnavailable as exc:
            return render_console(
                request,
                "ai/agent_settings.html",
                {
                    "user": user,
                    "session": None,
                    "outcome": "",
                    "error": f"The SOMA AI agent is unreachable ({exc}). "
                    "Your chat history was NOT touched.",
                },
                status=503,
            )
        outcome = result["status"]
    session = AIChatSession.objects.filter(
        tenant=tenant, actor=actor, status=AIChatSession.OPEN
    ).first()
    tone, text = _OUTCOME_TEXT.get(outcome, ("", ""))
    ctx = {
        "user": user,
        "session": session,
        "outcome": text,
        "outcome_tone": tone,
        "closed_count": AIChatSession.objects.filter(
            tenant=tenant, actor=actor, status=AIChatSession.CLOSED
        ).count(),
    }
    return render_console(request, "ai/agent_settings.html", ctx)
