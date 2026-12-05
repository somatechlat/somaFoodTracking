# ADR-SFT-006: SOMA AI via the Agent Zero agent (agente.soma.lat)

- Status: Accepted
- Date: 2026-12-04
- Deciders: somatech.dev engineering
- Tags: ai, integration, security

## Context

Every competitor in food traceability and cannabis seed-to-sale treats AI as an
afterthought. somatech.dev already operates a complete AI agent (an **Agent Zero**
agent with tools, internet access and memory) exposed over its external HTTP API
at `https://agente.soma.lat/api`. The platform must use this real agent everywhere
intelligence adds value — with **no stubs, no simulated output, no invented data**.

## Decision

1. **One real agent, one client.** `apps/ai/adapters.py` implements the exact
   Agent Zero external API protocol (`api_message` with `context_id` /
   `lifetime_hours`, `api_log_get`, `api_reset_chat`, `api_terminate_chat`,
   `api_files_get`), authenticated with `X-API-KEY`.
2. **Four intelligence capabilities** (`apps/ai/service.py`):
   - `assist_capture` — free-text operator notes → proposed CTE envelope;
   - `lot_story` — consumer narrative for the TrustQR journey, grounded in the
     lot's *real recorded events* (facts are supplied to the agent; it may not
     embellish);
   - `recall_risk` — blast-radius and next-actions analysis for a recall;
   - `ask` — natural-language Q&A over traceability data (multi-turn).
3. **Conversation continuity.** The Agent Zero `context_id` is persisted per
   (tenant, capability, subject) in `ai.AIInteraction`, so follow-up questions
   continue the same agent conversation until its TTL expires.
4. **Honest failure — never fabrication.** If the agent is unreachable or
   rejects a call, the API returns **503 problem+json** and the UI shows a real
   error state. No placeholder text is presented as an AI answer.
5. **Full audit.** Every agent call is recorded in `ai.AIInteraction`
   (capability, subject, actor, SHA-256 prompt digest — no raw PII at rest,
   context id, latency, outcome) per SEC-SFT-10.
6. **Transport security.** TLS is fully verified against the `certifi` CA
   bundle (macOS Python builds may lack a linked trust store; verification is
   never disabled).
7. **Configuration.** `SOMA_AI_API_BASE` (default `https://agente.soma.lat/api`),
   `SOMA_AI_API_KEY`, `SOMA_AI_TIMEOUT_S`, `SOMA_AI_PROJECT_NAME`
   (default `somafoodtracking`).
8. **Dedicated profile & project on the agent.** The platform owns exactly one
   Agent Zero profile (`/a0/usr/agents/somafoodtracking/`) and one project
   (`somafoodtracking`) — full identity/role definition versioned in
   `infra/agent-zero/`. Bundled profiles and any other agent/project on the
   server are never modified. The profile enforces identity isolation (SOMA AI
   only; never other Soma personas) and the never-invent-data rule at the
   prompt level.
9. **Perfect interaction hygiene.** The platform deletes agent chats it no
   longer needs: one-shot capabilities call `api_terminate_chat` immediately
   after their reply; multi-turn `ask` conversations are deleted explicitly via
   `POST /api/v1/ai/ask/end`. The agent's chat history stays clean.

## Consequences

- The platform's intelligence is as strong as the deployed agent (tools,
  internet, memory) and improves independently of this codebase.
- Unit tests verify *our* integration code at the HTTP boundary with recorded
  protocol exchanges; a live test (`SOMA_AI_LIVE=1`, marker `live`) verifies the
  real agent round-trip. Nothing in between is simulated.
- Agent outages degrade to explicit error states (and journey pages render
  without the story section), never to invented content.

## Amendments

- **2026-12-05 (SEC-SFT-06 hardening):** item 7's configuration surface changed —
  the API key is no longer an environment variable (`SOMA_AI_API_KEY` removed).
  It now lives in `somafoodtracking/secrets.json` (`AI_API_KEY`) and is loaded by
  the settings layer fail-closed (`somafoodtracking/secrets_loader.py`); the
  non-secret knobs `SOMA_AI_API_BASE`, `SOMA_AI_TIMEOUT_S`, `SOMA_AI_PROJECT_NAME`
  remain env-configurable. Reason: no credentials in environment variables; see
  SFT-09 §5.2. Rollback: reintroduce the env read in `settings.py` (not
  recommended).
