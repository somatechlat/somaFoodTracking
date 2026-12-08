# SPDX-License-Identifier: Apache-2.0
"""SOMA AI tests (ADR-SFT-006) — the Agent Zero client protocol and honest failures.

These tests verify OUR integration code at the HTTP boundary (a transport spy
records the exact requests). No product behavior is simulated: outputs asserted
here come from the recorded protocol, and the live test (opt-in) talks to the
real agent at agente.soma.lat.
"""
from __future__ import annotations

import io
import json
from urllib import error

import pytest

from apps.ai import service
from apps.ai.adapters import AgentUnavailable, AgentZeroClient, get_agent_client
from apps.ai.models import AIInteraction


class TransportSpy:
    """Records outgoing requests; returns queued real-shaped HTTP responses."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, req, timeout=None, **kwargs):
        self.requests.append(req)
        body = json.loads(req.data.decode())  # noqa: F841 — protocol shape check
        payload = self.responses.pop(0)
        return (
            io.BytesIO(json.dumps(payload).encode()) if payload is not None else io.BytesIO(b"{}")
        )

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _spy(monkeypatch, responses):
    spy = TransportSpy(responses)
    monkeypatch.setattr("apps.ai.adapters.urlrequest.urlopen", spy)
    return spy


@pytest.mark.django_db
class TestAgentZeroProtocol:
    def test_send_message_uses_exact_protocol(self, monkeypatch):
        spy = _spy(monkeypatch, [{"context_id": "ctx-1", "response": "hello"}])
        client = AgentZeroClient("https://agente.soma.lat/api", "KEY", 30)
        reply = client.send_message("hi", lifetime_hours=24)

        assert reply == type(reply)(response="hello", context_id="ctx-1")
        req = spy.requests[0]
        assert req.full_url == "https://agente.soma.lat/api/api_message"
        assert req.get_header("X-api-key") == "KEY"
        assert req.get_header("Content-type") == "application/json"
        body = json.loads(req.data.decode())
        assert body == {"message": "hi", "lifetime_hours": 24}

    def test_context_id_is_continued(self, monkeypatch):
        spy = _spy(monkeypatch, [{"context_id": "ctx-2", "response": "ok"}])
        client = AgentZeroClient("https://agente.soma.lat/api", "KEY", 30)
        client.send_message("next turn", context_id="ctx-1", lifetime_hours=24)
        body = json.loads(spy.requests[0].data.decode())
        assert body["context_id"] == "ctx-1"
        assert "project_name" not in body  # only on first message

    def test_terminate_chat_deletes_context(self, monkeypatch):
        spy = _spy(monkeypatch, [{"success": True}])
        client = AgentZeroClient("https://agente.soma.lat/api", "KEY", 30)
        client.terminate_chat("ctx-9")
        req = spy.requests[0]
        assert req.full_url.endswith("/api_terminate_chat")
        assert json.loads(req.data.decode()) == {"context_id": "ctx-9"}

    def test_error_field_raises_honestly(self, monkeypatch):
        _spy(monkeypatch, [{"error": "bad key"}])
        client = AgentZeroClient("https://agente.soma.lat/api", "KEY", 30)
        with pytest.raises(AgentUnavailable, match="bad key"):
            client.send_message("hi")

    def test_missing_key_is_honest(self, settings):
        settings.SOMA = {**settings.SOMA, "AI_API_KEY": ""}
        with pytest.raises(AgentUnavailable) as exc:
            get_agent_client()
        message = str(exc.value)
        assert "AI_API_KEY" in message
        assert "secrets.json" in message, "remediation must point at the secrets file"

    def test_default_endpoint_is_the_real_agent(self, settings):
        settings.SOMA = {**settings.SOMA, "AI_API_KEY": "k", "AI_API_BASE": ""}
        assert get_agent_client().api_base == "https://agente.soma.lat/api"


@pytest.mark.django_db
class TestService:
    def test_one_shot_deletes_its_chat(self, tenant, monkeypatch):
        from apps.traceability.models import Lot

        Lot.objects.create(tenant=tenant, lot_ref="LOT-X")
        # Responses: send_message -> then api_terminate_chat -> then next send...
        spy = _spy(
            monkeypatch,
            [
                {"context_id": "ctx-A", "response": "Story one."},
                {"success": True},  # one-shot chat deleted
                {"context_id": "ctx-B", "response": "Story two."},
                {"success": True},  # one-shot chat deleted
            ],
        )
        first = service.lot_story(tenant, "LOT-X")
        second = service.lot_story(tenant, "LOT-X")
        assert first["response"] == "Story one."
        assert first["context_id"] == ""  # chat was deleted — no continuity kept
        assert second["response"] == "Story two."
        assert spy.requests[1].full_url.endswith("/api_terminate_chat")
        assert spy.requests[3].full_url.endswith("/api_terminate_chat")
        assert AIInteraction.objects.filter(capability="lot_story", ok=True).count() == 2

    def test_ask_keeps_chat_until_end_conversation(self, tenant, monkeypatch):
        spy = _spy(
            monkeypatch,
            [
                {"context_id": "ctx-Q", "response": "Answer one."},
                {"context_id": "ctx-Q", "response": "Answer two."},
                {"success": True},  # end_conversation -> api_terminate_chat
            ],
        )
        first = service.ask(tenant, "What is a CTE?")
        second = service.ask(tenant, "And a KDE?")
        assert first["context_id"] == "ctx-Q"  # multi-turn continuity
        assert second["context_id"] == "ctx-Q"
        body = json.loads(spy.requests[1].data.decode())
        assert body["context_id"] == "ctx-Q"  # second turn continued the chat

        result = service.end_conversation(tenant)
        assert result["status"] == "deleted"
        assert spy.requests[2].full_url.endswith("/api_terminate_chat")
        assert service.end_conversation(tenant)["status"] == "no_conversation"

    def test_missing_lot_never_calls_the_agent(self, tenant):
        result = service.lot_story(tenant, "NOPE")
        assert result["status"] == "not_found"
        assert "No traceability data" in result["response"]

    def test_unreachable_agent_raises_not_fakes(self, tenant, monkeypatch):
        from apps.traceability.models import Lot

        Lot.objects.create(tenant=tenant, lot_ref="LOT-Y")

        def boom(req, timeout=None, **kwargs):
            raise error.URLError("connection refused")

        monkeypatch.setattr("apps.ai.adapters.urlrequest.urlopen", boom)
        with pytest.raises(AgentUnavailable, match="unreachable"):
            service.lot_story(tenant, "LOT-Y")
        assert AIInteraction.objects.filter(ok=False).exists()  # audited honestly


@pytest.mark.live
@pytest.mark.skipif(
    __import__("os").environ.get("SOMA_AI_LIVE") != "1",
    reason="live agent test — set SOMA_AI_LIVE=1 to run against agente.soma.lat",
)
@pytest.mark.django_db
def test_live_agent_roundtrip(tenant):
    """Talks to the real SOMA AI agent (agente.soma.lat). Runs when SOMA_AI_LIVE=1."""
    result = service.ask(tenant, "Reply with exactly: SOMA LIVE TEST OK", actor="pytest")
    assert result["status"] == "ok"
    assert result["response"]
    assert result["context_id"]
    # Perfect interaction management: delete the test chat from the agent.
    assert service.end_conversation(tenant)["status"] == "deleted"


class TestActorScopingF14:
    def test_actors_never_share_chat_context(self, tenant, monkeypatch):
        spy = _spy(
            monkeypatch,
            [
                {"context_id": "ctx-alice", "response": "A1."},
                {"context_id": "ctx-bob", "response": "B1."},
                {"context_id": "ctx-alice", "response": "A2."},
            ],
        )
        first = service.ask(tenant, "Question A", actor="alice")
        other = service.ask(tenant, "Question B", actor="bob")
        again = service.ask(tenant, "Follow-up A", actor="alice")

        assert first["context_id"] == "ctx-alice"
        assert other["context_id"] == "ctx-bob"
        # Bob's turn must NOT continue Alice's chat (F-14 regression).
        bob_body = json.loads(spy.requests[1].data.decode())
        assert bob_body.get("context_id") in ("", None)
        # Alice's follow-up continues HER chat.
        alice_body = json.loads(spy.requests[2].data.decode())
        assert alice_body["context_id"] == "ctx-alice"
        assert again["context_id"] == "ctx-alice"

    def test_end_conversation_is_actor_scoped(self, tenant, monkeypatch):
        _spy(
            monkeypatch,
            [
                {"context_id": "ctx-alice", "response": "A1."},
                {"context_id": "ctx-bob", "response": "B1."},
                {"success": True},
                {"success": True},
            ],
        )
        service.ask(tenant, "Q", actor="alice")
        service.ask(tenant, "Q", actor="bob")
        assert service.end_conversation(tenant, actor="alice")["status"] == "deleted"
        assert service.end_conversation(tenant, actor="bob")["status"] == "deleted"


class TestCleanupLoggerF13:
    def test_one_shot_cleanup_failure_does_not_nameerror(self, tenant, monkeypatch):
        from apps.traceability.models import Lot

        Lot.objects.create(tenant=tenant, lot_ref="LOT-LOG")
        # send_message ok, but terminate_chat fails -> must log a warning, not crash.
        _spy(
            monkeypatch,
            [
                {"context_id": "ctx-Z", "response": "Story."},
                {"error": "agent busy"},
            ],
        )
        result = service.lot_story(tenant, "LOT-LOG")  # F-13: would raise NameError before
        assert result["status"] == "ok"
        assert result["response"] == "Story."
