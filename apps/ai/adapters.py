# SPDX-License-Identifier: Apache-2.0
"""Agent Zero client — the real SOMA AI agent at agente.soma.lat (ADR-SFT-006).

Speaks the Agent Zero external HTTP API exactly (X-API-KEY auth):

  POST /api_message        {message, context_id?, lifetime_hours?, project_name?,
                            agent_profile?, attachments?} -> {response, context_id}
  POST /api_log_get        {context_id}                    -> execution log items
  POST /api_reset_chat     {context_id}                    -> clear history, keep id
  POST /api_terminate_chat {context_id}                    -> destroy context
  POST /api_files_get      {path}                          -> files (base64)

No stubs, no simulated output: if the agent is unreachable, callers get an
honest `AgentUnavailable` and the platform shows a real error state.
"""
from __future__ import annotations

import json
import logging
import ssl
from dataclasses import dataclass
from urllib import error
from urllib import request as urlrequest

import certifi
from django.conf import settings

logger = logging.getLogger(__name__)

DEFAULT_API_BASE = "https://agente.soma.lat/api"


class AgentUnavailable(Exception):
    """The Agent Zero gateway is unreachable or rejected the call."""


@dataclass(frozen=True)
class AgentReply:
    response: str
    context_id: str


class AgentZeroClient:
    """Thin, faithful client for the Agent Zero external API."""

    def __init__(self, api_base: str, api_key: str, timeout_s: float = 300.0):
        self.api_base = api_base.rstrip("/")
        self.api_key = api_key
        self.timeout_s = timeout_s

    def _call(self, endpoint: str, payload: dict) -> dict:
        body = json.dumps(payload).encode()
        req = urlrequest.Request(
            f"{self.api_base}/{endpoint}",
            data=body,
            method="POST",
            headers={"Content-Type": "application/json", "X-API-KEY": self.api_key},
        )
        # Full TLS verification against the certifi CA bundle (macOS Python
        # builds may lack a linked system trust store — never skip verification).
        context = ssl.create_default_context(cafile=certifi.where())
        try:
            with urlrequest.urlopen(req, timeout=self.timeout_s, context=context) as resp:
                data = json.loads(resp.read().decode())
        except error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:500]
            raise AgentUnavailable(f"{endpoint} returned HTTP {exc.code}: {detail}") from exc
        except (error.URLError, TimeoutError) as exc:
            raise AgentUnavailable(f"{endpoint} unreachable: {exc}") from exc
        except ValueError as exc:
            raise AgentUnavailable(f"{endpoint} returned invalid JSON: {exc}") from exc
        if isinstance(data, dict) and data.get("error"):
            raise AgentUnavailable(f"{endpoint} error: {data['error']}")
        return data

    def send_message(
        self,
        message: str,
        *,
        context_id: str = "",
        lifetime_hours: float = 24.0,
        project_name: str = "",
        agent_profile: str = "",
    ) -> AgentReply:
        payload: dict = {"message": message, "lifetime_hours": lifetime_hours}
        if context_id:
            payload["context_id"] = context_id
        if project_name and not context_id:  # project_name applies to first message
            payload["project_name"] = project_name
        if agent_profile:
            payload["agent_profile"] = agent_profile
        data = self._call("api_message", payload)
        response = data.get("response", "")
        new_context = str(data.get("context_id", ""))
        if not response and not new_context:
            raise AgentUnavailable(f"api_message returned no response: {data}")
        return AgentReply(response=response, context_id=new_context or context_id)

    def log_get(self, context_id: str) -> dict:
        return self._call("api_log_get", {"context_id": context_id})

    def reset_chat(self, context_id: str) -> dict:
        return self._call("api_reset_chat", {"context_id": context_id})

    def terminate_chat(self, context_id: str) -> dict:
        return self._call("api_terminate_chat", {"context_id": context_id})


# The dedicated SomaFoodTracking profile & project on the agent (ADR-SFT-006):
# one isolated profile and one project, created for this platform only.
DEFAULT_AGENT_PROFILE = "somafoodtracking"


def get_agent_client() -> AgentZeroClient:
    """The SOMA AI agent client. Key comes from secrets.json (AI_API_KEY);
    endpoint/timeout from the non-secret SOMA_AI_* runtime knobs."""
    conf = settings.SOMA
    api_base = conf.get("AI_API_BASE") or DEFAULT_API_BASE
    api_key = conf.get("AI_API_KEY", "")
    if not api_key:
        raise AgentUnavailable(
            "AI_API_KEY is not configured — set it in somafoodtracking/secrets.json "
            "to the Agent Zero external API key (Settings > External Services in "
            "the agent UI)."
        )
    return AgentZeroClient(api_base, api_key, conf.get("AI_TIMEOUT_S", 300.0))
