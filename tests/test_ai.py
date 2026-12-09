# SPDX-License-Identifier: Apache-2.0
"""SOMA AI tests (ADR-SFT-006) — chat sessions (DEC-L28), the Agent Zero client
protocol and honest failures.

DEC-L28 (owner, 2026-12-08): TENANT + USER, one open chat per pair — a single
living conversation reused every turn and every capability, cleared ONLY by the
user pressing "Clear chat history" (the agent-settings button). Nothing else
deletes or expires a chat on our side.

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
from apps.ai.models import AIChatSession, AIInteraction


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
class TestChatSessionLifecycle:
    """DEC-L28: TENANT + USER, one open chat per pair — reuse until the user
    presses "Clear chat history"."""

    def test_first_turn_opens_one_session_per_tenant_user(self, tenant, monkeypatch):
        spy = _spy(monkeypatch, [{"context_id": "ctx-1", "response": "Answer."}])
        result = service.ask(tenant, "What is a CTE?", actor="alice")

        assert result["status"] == "ok"
        assert result["context_id"] == "ctx-1"
        session = AIChatSession.objects.get(tenant=tenant, actor="alice", status="open")
        assert session.context_id == "ctx-1"
        assert session.turn_count == 1
        assert spy.requests[0].full_url.endswith("/api_message")

    def test_all_capabilities_share_one_chat_window(self, tenant, monkeypatch):
        from apps.traceability.models import Lot

        Lot.objects.create(tenant=tenant, lot_ref="LOT-S")
        spy = _spy(
            monkeypatch,
            [
                {"context_id": "ctx-S", "response": "Answer."},
                {"context_id": "ctx-S", "response": "Story."},
                {"context_id": "ctx-S", "response": "Capture."},
            ],
        )
        service.ask(tenant, "What is a KDE?", actor="alice")
        service.lot_story(tenant, "LOT-S", actor="alice")
        service.assist_capture(tenant, "harvested 100 kg", actor="alice")

        # Every turn after the first continued the SAME chat window (TENANT+USER);
        # the first turn opens it (no context_id yet).
        bodies = [json.loads(r.data.decode()) for r in spy.requests]
        assert "context_id" not in bodies[0]
        assert bodies[1]["context_id"] == "ctx-S"
        assert bodies[2]["context_id"] == "ctx-S"
        # Exactly one open session — no per-capability windows.
        assert (
            AIChatSession.objects.filter(tenant=tenant, actor="alice", status="open").count() == 1
        )
        assert AIChatSession.objects.filter(tenant=tenant, actor="alice").count() == 1

    def test_reply_never_deletes_the_chat(self, tenant, monkeypatch):
        spy = _spy(monkeypatch, [{"context_id": "ctx-N", "response": "Story."}])
        service.ask(tenant, "Hello", actor="alice")
        # The old one-shot behavior deleted the chat after each reply — DEC-L28
        # forbids that: the window stays open until the user clears it.
        assert not any(r.full_url.endswith("/api_terminate_chat") for r in spy.requests)
        assert AIChatSession.objects.get(tenant=tenant, actor="alice").status == "open"

    def test_context_rotation_is_persisted(self, tenant, monkeypatch):
        _spy(
            monkeypatch,
            [
                {"context_id": "ctx-old", "response": "One."},
                {"context_id": "ctx-new", "response": "Two."},
            ],
        )
        service.ask(tenant, "First", actor="alice")
        service.ask(tenant, "Second", actor="alice")
        session = AIChatSession.objects.get(tenant=tenant, actor="alice", status="open")
        assert session.context_id == "ctx-new"  # the agent rotated — we follow
        assert session.turn_count == 2

    def test_clear_chat_history_button_is_the_only_reset(self, tenant, monkeypatch):
        spy = _spy(
            monkeypatch,
            [
                {"context_id": "ctx-R", "response": "One."},
                {"success": True},  # Clear chat history -> api_terminate_chat
                {"context_id": "ctx-R2", "response": "Fresh."},
            ],
        )
        service.ask(tenant, "First", actor="alice")
        result = service.reset_session(tenant, actor="alice")  # the settings button

        assert result["status"] == "deleted"
        assert spy.requests[1].full_url.endswith("/api_terminate_chat")
        assert json.loads(spy.requests[1].data.decode()) == {"context_id": "ctx-R"}

        # Next turn starts a genuinely fresh window.
        service.ask(tenant, "After clearing", actor="alice")
        body = json.loads(spy.requests[2].data.decode())
        assert "context_id" not in body
        assert (
            AIChatSession.objects.filter(tenant=tenant, actor="alice", status="closed").count() == 1
        )
        assert (
            AIChatSession.objects.get(tenant=tenant, actor="alice", status="open").context_id
            == "ctx-R2"
        )

    def test_clear_without_open_chat_is_honest(self, tenant):
        result = service.reset_session(tenant, actor="alice")
        assert result["status"] == "no_conversation"

    def test_clear_when_agent_unreachable_closes_locally_then_retries(self, tenant, monkeypatch):
        spy = _spy(
            monkeypatch,
            [
                {"context_id": "ctx-P", "response": "One."},
                {"error": "agent busy"},  # terminate fails -> honest pending state
                {"success": True},  # retried on the next turn
                {"context_id": "ctx-P2", "response": "Two."},
            ],
        )
        service.ask(tenant, "First", actor="alice")
        result = service.reset_session(tenant, actor="alice")
        assert result["status"] == "closed_remote_pending"
        session = AIChatSession.objects.get(tenant=tenant, actor="alice", status="closed")
        assert session.remote_cleanup_pending is True

        # The next turn flushes the pending remote deletion before speaking.
        service.ask(tenant, "Second", actor="alice")
        assert spy.requests[2].full_url.endswith("/api_terminate_chat")
        assert json.loads(spy.requests[2].data.decode()) == {"context_id": "ctx-P"}
        assert (
            AIChatSession.objects.get(
                tenant=tenant, actor="alice", status="closed"
            ).remote_cleanup_pending
            is False
        )

    def test_end_conversation_is_the_same_reset(self, tenant, monkeypatch):
        _spy(
            monkeypatch,
            [
                {"context_id": "ctx-E", "response": "One."},
                {"success": True},
            ],
        )
        service.ask(tenant, "Q", actor="alice")
        # Legacy API shape kept: it now clears the user's whole chat history.
        result = service.end_conversation(tenant, actor="alice")
        assert result["status"] == "deleted"
        assert service.end_conversation(tenant, actor="alice")["status"] == "no_conversation"


@pytest.mark.django_db
class TestHonestFailures:
    def test_missing_lot_never_calls_the_agent(self, tenant):
        result = service.lot_story(tenant, "NOPE", actor="alice")
        assert result["status"] == "not_found"
        assert "No traceability data" in result["response"]

    def test_unreachable_agent_raises_not_fakes(self, tenant, monkeypatch):
        from apps.traceability.models import Lot

        Lot.objects.create(tenant=tenant, lot_ref="LOT-Y")

        def boom(req, timeout=None, **kwargs):
            raise error.URLError("connection refused")

        monkeypatch.setattr("apps.ai.adapters.urlrequest.urlopen", boom)
        with pytest.raises(AgentUnavailable, match="unreachable"):
            service.lot_story(tenant, "LOT-Y", actor="alice")
        assert AIInteraction.objects.filter(ok=False).exists()  # audited honestly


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

    def test_clear_history_is_actor_scoped(self, tenant, monkeypatch):
        _spy(
            monkeypatch,
            [
                {"context_id": "ctx-alice", "response": "A1."},
                {"context_id": "ctx-bob", "response": "B1."},
                {"success": True},
            ],
        )
        service.ask(tenant, "Q", actor="alice")
        service.ask(tenant, "Q", actor="bob")
        # Alice clears HER history; Bob's window stays open (DEC-L28).
        assert service.reset_session(tenant, actor="alice")["status"] == "deleted"
        assert (
            AIChatSession.objects.get(tenant=tenant, actor="bob", status="open").context_id
            == "ctx-bob"
        )


class TestPortalVisitorIdentity:
    def test_each_scan_visitor_gets_their_own_identity(self, rf):
        from apps.portal.views import scan_actor

        a = scan_actor(rf.get("/t/L-1/"))
        b = scan_actor(rf.get("/t/L-1/"))
        assert a != b, "two anonymous scans must never share one chat"
        assert a.startswith("scan:")
        # The same visitor (cookie) keeps the same identity across visits.
        vid = a.split(":", 1)[1]
        again = scan_actor(rf.get("/t/L-1/", HTTP_COOKIE=f"sft_visitor={vid}"))
        assert again == a


@pytest.mark.live
@pytest.mark.skipif(
    __import__("os").environ.get("SOMA_AI_LIVE") != "1",
    reason="live agent test — set SOMA_AI_LIVE=1 to run against agente.soma.lat",
)
@pytest.mark.django_db
def test_live_agent_session_reuse_and_clear(tenant):
    """Talks to the real SOMA AI agent (agente.soma.lat). Runs when SOMA_AI_LIVE=1.

    Proves DEC-L28 end to end: one window reused across turns, cleared only by
    the explicit reset — then a genuinely fresh window.
    """
    first = service.ask(tenant, "Reply with exactly: SOMA LIVE ONE", actor="pytest-live")
    assert first["status"] == "ok"
    assert first["context_id"]
    second = service.ask(tenant, "Reply with exactly: SOMA LIVE TWO", actor="pytest-live")
    assert second["context_id"] == first["context_id"], "the window must be reused"

    cleared = service.reset_session(tenant, actor="pytest-live")
    assert cleared["status"] == "deleted"
    third = service.ask(tenant, "Reply with exactly: SOMA LIVE THREE", actor="pytest-live")
    assert third["context_id"] != first["context_id"], "clearing must start a fresh window"
    service.reset_session(tenant, actor="pytest-live")  # leave the agent clean
