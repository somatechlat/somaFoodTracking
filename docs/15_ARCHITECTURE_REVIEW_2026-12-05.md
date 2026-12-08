# SomaFoodTracking — Architecture Review (2026-12-05)

Author: ARCHITECT review agent. Scope: independent code review of apps/, somafoodtracking/,
somaflutter/ (historical — deleted per DEC-L24), tests/ against the SFT docs (02/03/06/07/09/11/14).
Every finding cites files actually read. Read-only review; no code was changed.

> **Status note (2026-12-08).** This is a dated review record (2026-12-05). At the time of the
> review the client was **Flutter/Dart (`somaflutter/`)** — it was the client then; the client
> platform migrated to TypeScript (`soma-ts/`) per owner decision DEC-L24 on 2026-12-08 and
> `somaflutter/` is deleted. The **historical** Flutter findings (F-15, F-23 and the sync-queue test
> gap) concern the deleted codebase and are superseded; the remaining findings
> target the Django backend, which is unchanged by DEC-L24.

## Executive summary

1. The domain core (CTE/KDE catalog, envelope validation, hash chain, FDA exporter) is genuinely
   well built and well tested — the weakest layer is everything around concurrency and tenancy.
2. The per-tenant hash chain — the platform's central integrity claim — forks under concurrent
   ingest: `record_event` does an unlocked read-modify-write of the chain head (F-02).
3. Tenant binding is header-trusting: a Bearer credential for tenant A can write events into
   tenant B via `X-Tenant` (F-01), and event status is readable unauthenticated across tenants (F-03).
4. Lot genealogy (`LotRelation`) is never written by any code path; recall blast-radius traversal
   does not exist (F-06) — two headline FRs are model-only today.
5. Fabric "anchoring" is a placeholder that still writes `fabric_status="anchored"` with a fake tx
   ref (F-05) — this is the kind of fake the project forbids.
6. The outbox dispatcher claims `select_for_update` semantics it does not have (F-07).
7. The consumer QR path synchronously calls Agent Zero with a 300 s timeout (F-08).
8. API scopes are stored but never enforced (F-09); console auth is a homegrown password login
   against a model documented as "no local password store" (F-10).
9. REQ-26 (1M events, ingest ≥ 100/s) is not reachable with current indexes and per-event
   round-trips; several query patterns are unbounded (F-12, F-18).
10. Test suite is strong on domain/bridge/compliance, empty for trust, recall, sustainability,
    outbox, tenant isolation and the Flutter sync queue (historical — the Flutter client is deleted per DEC-L24).

## Findings

| ID | Sev | Area | Evidence (read) | Impact | Recommended change |
|----|-----|------|-----------------|--------|--------------------|
| F-01 | Critical | Tenancy / API | `apps/traceability/api/views.py:36-41,60` — tenant resolved from `X-Tenant`/`?tenant=` only; `record_event` takes `envelope.tenant_slug` verbatim (`application/record_event.py:55`). No comparison with `request.auth.tenant`. Same fallback in `apps/ai/api/views.py:17-24` and `apps/interop/api/views.py:40-46` | Cross-tenant write: any valid key posts events into any tenant; cross-tenant read via AI endpoints | Add `TenantScopedPermission` (e.g. `apps/identity/permissions.py`) that pins tenant to `request.auth.tenant` when a credential is present, and reject header/cred mismatches with 403; apply in traceability, ai, interop, compliance views |
| F-02 | Critical | Traceability core | `apps/traceability/application/record_event.py:73-75` — `last = Event.objects.filter(tenant=…).order_by("-chain_index").first()` then `chain_index = last.chain_index + 1`, no `select_for_update` (repo-wide grep: zero occurrences) and no unique `(tenant, chain_index)` (`models.py:149-154`) | Two concurrent ingests read the same head → duplicated chain_index and a forked chain; tamper-evidence (NFR-SFT-11) silently broken; serialization also caps ingest below REQ-26 | Lock the tenant row (`Tenant.objects.select_for_update().get(...)`) or a per-tenant advisory lock inside the existing `transaction.atomic`; add `UniqueConstraint(tenant, chain_index)`; consider a batch ingest API + preallocated chain ranges for ≥100 events/s |
| F-03 | High | Tenancy / API | `apps/traceability/api/views.py:98-113` — `EventStatusView` sets `authentication_classes=[]`, `permission_classes=[]` and does `get_object_or_404(Event, id=event_id)` with no tenant filter | Unauthenticated cross-tenant read of event status, hash, fabric status, warnings by enumerable ULID | Require auth on this endpoint and scope to `event.tenant == cred.tenant` (public consumers use the journey endpoint, which is redacted) |
| F-04 | High | Idempotency | `record_event.py:58-62` filter-then-create; `models.py:145` `idempotency_key` has `db_index=True` only; index `(tenant, idempotency_key)` (`models.py:153`) is non-unique | Concurrent retries with the same `Idempotency-Key` create duplicate events — exactly what the header exists to prevent (SFT-07 §2) | `UniqueConstraint(tenant, idempotency_key)` with a partial condition `~Q(idempotency_key="")`; catch `IntegrityError` and re-read the winner |
| F-05 | High | Interop / ledger | `apps/interop/adapters/ledger.py:36-55` — `FabricLedgerAdapter.anchor` only logs and returns `fabric:{hash[:16]}`; `apps/interop/tasks.py:52-59` then writes `fabric_status="anchored"` and the fake ref to the Event | Events claim Fabric anchoring that never happened (auditors will call this fabricated evidence); violates the project's own no-stubs rule | Until the Fabric SDK client exists (R-SFT-013), `anchor()` must raise `NotImplementedError`/`AgentUnavailable`-style error and the handler must leave `fabric_status` unset or `"baseline"`; never write `"anchored"` without a real tx id |
| F-06 | High | Genealogy / recall | `apps/traceability/models.py:71-96` `LotRelation` is defined but grep shows zero writes outside the model + migration; `apps/recall/services.py` contains only `propose_credit_note` — no genealogy traversal | FR-SFT-03/05 genealogy and FR-SFT-17..21 recall scoping "by lot genealogy" are model-only; a real recall cannot compute its blast radius | In `record_event`, for `CONSERVATION_CTE_TYPES` write `LotRelation` edges (inputs→outputs) inside the same transaction; add `recall/services.py::impact_lots()` doing a recursive CTE traversal of `LotRelation`/`EventLot`; seed tests for split/merge |
| F-07 | High | Outbox | `apps/interop/tasks.py:27-48` — docstring claims "claimed with `select_for_update` semantics via status transition"; actual code is `filter(status=PENDING)[:batch_size]` with no lock and no claim. On failure `status` stays `pending`, `next_attempt_at` never advances, and `raise self.retry()` aborts the whole batch | Concurrent Celery workers double-anchor/double-deliver; one poison entry blocks every later entry in the batch; retry backoff is task-level, not per-entry | Claim rows with `select_for_update(skip_locked=True)` + `status="in_progress"`; on failure set per-entry `next_attempt_at` with exponential backoff and continue the batch; fix the docstring to match |
| F-08 | High | Portal / AI | `apps/portal/views.py:87-95` — `journey()` calls `ai_service.lot_story` inline; `apps/ai/adapters.py:45-61` timeout is `AI_TIMEOUT_S=300` (`settings.py:167`); no caching anywhere in `apps/ai/service.py` | A QR scan can block up to 5 minutes; docs/11 targets QR page p95 ≤ 1 s; every scan also spawns a full agent conversation (cost) | Generate the story asynchronously (outbox/Celery on first scan) and serve the cached text from `AIInteraction` or a `Lot.ai_story` field; hard-cap the inline timeout at ≤2 s and degrade gracefully |
| F-09 | Medium | Identity | `apps/identity/models.py:100` `scopes` field; `authentication.py:37` "carries tenant + scopes for authorization" — grep shows no permission class anywhere reads `scopes` | SEC-SFT-02 "scoped keys" is cosmetic; a `lots:read` key can call `ai:use` or post events | `ScopePermission("events:write")` etc. applied per view; fail closed when the scope list is empty for machine creds |
| F-10 | Medium | Console auth | `apps/farm/views.py:42-47` homegrown login with `check_password(..., user.password)`, no `session.cycle_key()`, no lockout; `apps/identity/models.py:61` keeps a `password` column while docs/09 SEC-SFT-01 says "no local password store for humans"; `apps/portal/console.py:26-28` falls back to `Tenant.objects.first()` | Session fixation risk; drift from the documented OIDC plan (SEC-SFT-01); arbitrary-tenant branding fallback | `cycle_key()` on login + rate limiting now; schedule OIDC as the single console auth path and drop the password column in the same migration that lands the IdP wiring (coordinate with the security agent — settings/secrets half of this is theirs) |
| F-11 | Medium | Portal tenancy | `apps/portal/views.py:26-30` `_single_tenant()` returns `tenants[0]`; `Lot.lot_ref` is unique per tenant only (`models.py:63-65`) | In a multi-tenant deployment `/t/<lot_ref>` resolves against an arbitrary tenant — consumers can see the wrong product's journey | Resolve tenant from the QR host/path (e.g. `/<tenant>/t/<lot_ref>`) or the digital link's GS1 GLN; keep `tenants[0]` only as single-tenant fallback |
| F-12 | Medium | Compliance / perf | `apps/compliance/fda_export.py:287-304` loads the whole tenant event set, then per event queries `EventLot` (line 300); `RowContext.crop()` (64-69) and `.facility()` (60-62) run fresh queries per *column* call (up to 4×/row); `apps/compliance/fda_export.py:68` imports `apps.farm.models`, `apps/compliance/views.py:15` imports `apps.farm.services` | O(events × columns) queries and unbounded in-memory workbook — timeout risk at REQ-26 scale; cross-context coupling | Prefetch `EventLot` + `lot__organization` for all rows in one query; batch-load Crop/Facility into dicts keyed by lot/org; stream or cap the workbook. Coupling verdict: compliance→farm is *directionally* acceptable (nothing imports compliance back, and the import is already function-local), but move it behind a small read interface (`apps/farm/queries.py`) so compliance stops reaching into farm ORM details |
| F-13 | Medium | AI | `apps/ai/service.py:78` calls `logger.warning(...)` but the module never imports/defines `logger` (grep: single occurrence, line 78) | The "one-shot chat cleanup failed" path raises `NameError`, turning an honest degradation into a 500 | Define `logger = logging.getLogger(__name__)` at module top (line ~25) |
| F-14 | Medium | AI | `apps/ai/service.py:36-41,149-155` — `ask()` reuses the agent context per (tenant, capability, subject) across *all* actors; `end_conversation` (158-172) clears it for everyone | Two users asking about the same lot share one agent chat history — cross-user context bleed inside the agent | Scope the context key by actor (or per session id) in `_last_context`/`ask` |
| F-15 | Medium | Flutter (historical — client deleted, DEC-L24) | `somaflutter/lib/src/core/offline/sync_queue.dart:71-84` `flush()` breaks on any failure, incl. permanent 4xx; `core/api/api_client.dart:47-52,100-104` never sends `X-Tenant` | One invalid event dead-letters the whole offline queue forever (head-of-line blocking); multi-tenant posts get 400 "tenant-required" | Dead-letter 4xx-validation items (keep 5xx/429 retryable, preserve FIFO); send `X-Tenant` from the branding/tenant config in `_headers`; add sync_queue tests (only `theme_engine_test.dart` exists today) |
| F-16 | Medium | OpenAPI | Ran `uv run python manage.py spectacular`: `apps/compliance/api.py:19` FDASpreadsheetView — "unable to guess serializer … Ignoring view for now" (excluded from schema); 9 warnings: no `OpenApiAuthenticationExtension` for `BearerTokenAuthentication` | The published contract omits the FDA endpoint and documents *no security scheme* at all | Add `@extend_schema` + an octet-stream/xlsx response serializer to FDASpreadsheetView; register a `OpenApiAuthenticationExtension` subclass for `BearerTokenAuthentication` (e.g. in `apps/identity/authentication.py`) |
| F-17 | Medium | Domain purity | Two hash chains: `apps/core/hashing.py` (bytes, `allow_nan=False`, verify over (prev,payload,hash)) vs `apps/traceability/domain/hashing.py` (str, no `allow_nan`, verify over (prev,payload)); the latter claims it "matches" the former | Same digest algorithm today, but divergent canonicalization (NaN/Infinity) can fork the chain silently later; dead duplication | Keep one implementation — the domain copy (`record_event` uses it) — and have `core/hashing.py` delegate or be deleted; assert parity in `tests/test_domain_hashing.py` |
| F-18 | Medium | Perf / REQ-26 | `models.py:151-154` Event indexes: `(tenant, cte_type, -occurred_at)` and `(tenant, idempotency_key)`; the ingest head lookup orders by `chain_index` (record_event.py:73) and journey sorts by `occurred_at` across types (api/views.py:138) — neither path is covered. `OutboxEntry` query `filter(status=PENDING).order_by(next_attempt_at)` (`tasks.py:27-29`) uses two separate single-column indexes | Per-ingest sort of up to 1M rows; journey and outbox scans slow linearly; REQ-26 ingest ≥ 100/s unachievable as written | Migration adding `Index(tenant, chain_index)`, `Index(tenant, occurred_at)`, `Index(status, next_attempt_at)` on OutboxEntry; pair with F-02 locking and a bulk-ingest endpoint |
| F-19 | Medium | Interop | `apps/interop/api/views.py:71-77` passes one `mapping.idempotency_key` to `record_event` for *every* envelope of a document | Latent: today all handlers emit ≤1 envelope (`bridge/mapping.py`), but the first multi-envelope mapping will silently drop all events after the first (idempotency replay returns event #1) | Derive per-envelope keys (suffix `:{idx}` or cte_type) in `BridgeMapping` or the view; add a contract test with a two-envelope document |
| F-20 | Medium | Farm | `apps/farm/services.py:124` idempotency key `farm:{lot_ref}:{kind}:{date}:{product}` | Two real sprays of the same product on the same day collapse into one event (second is a silent no-op) — data loss in a regulated record | Include a sequence/time component, or return the replayed event and surface it in the console as "already logged" |
| F-21 | Medium | Validation | `domain/events.py:126-129` qty validated only when numeric (string quantities pass unchecked); 131-132 conservation skipped if either side is empty; `Lot.quantity` never updated by events (models.py:56) | Non-numeric quantities enter the chain; a "transformation" with only inputs bypasses FR-SFT-05 tolerance; no cross-event quantity conservation exists | Parse-coerce quantities (reject non-numeric); require both sides for `CONSERVATION_CTE_TYPES`; maintain lot balance in `record_event` or document explicitly that conservation is per-event only |
| F-22 | Low | Misc | `_REDACT_KEYS` duplicated `portal/views.py:22-23` vs `traceability/api/views.py:160-161`; dead `get_cte_type_display` branch `api/views.py:145-146`; `BridgeIngestView` hardcodes `late_skew_hours=72, tolerance_pct=0.5` (`interop/api/views.py:75`) instead of `settings.SOMA`; `SomaUser.is_authenticated` always True (`identity/models.py:73-75`); dev CORS echoes any Origin (`interop/middleware.py:33-41`) | Drift risk in redaction rules (FR-SFT-16), config drift, misleading auth semantics | Single shared redaction constant (e.g. `apps/traceability/domain/redaction.py`); use `settings.SOMA` in the bridge; drop the `is_authenticated` override; keep CORS dev-only but pin an allowlist |
| F-23 | Low | Flutter (historical — client deleted, DEC-L24) | `sync_queue.dart` stores full envelopes (incl. KDEs) unencrypted, unbounded, in SharedPreferences | Sensitive KDEs at rest on shared devices; queue can grow without limit | Cap queue length, encrypt or drop sensitive KDEs before enqueue (align with SEC-SFT-05) |

### Security-agent overlap (NOT double-counted here)

The following are in `somafoodtracking/settings.py` and belong to the concurrent security agent's
rewrite (secrets.json, Postgres-only, no env credentials): the hardcoded dev `AI_API_KEY` literal
(settings.py:165), the `SECRET_KEY` dev fallback (line 15-17), and the sqlite fallback (lines 43-49).
They are acknowledged but deliberately excluded from the Top-10 below.

## Proposed changes — Top 10 (actionable order)

1. **Tenant binding on every API surface** (F-01, F-03) — `apps/identity/permissions.py` + apply to
   traceability/ai/interop views; regression tests with two tenants. Effort: **M**.
2. **Concurrency-safe hash chain + unique constraints** (F-02, F-04) — `select_for_update` on the
   tenant row in `record_event`, `UniqueConstraint(tenant, chain_index)` and partial-unique on
   `(tenant, idempotency_key)`. Effort: **M**.
3. **Stop reporting fake Fabric anchoring** (F-05) — `interop/adapters/ledger.py` raises until the
   SDK lands; `tasks.py` never writes `"anchored"` without a real tx. Effort: **S**.
4. **Materialize lot genealogy + recall blast radius** (F-06) — write `LotRelation` in
   `record_event`; `recall/services.py::impact_lots()` recursive traversal + tests. Effort: **L**.
5. **Honest outbox dispatcher** (F-07) — `skip_locked` claim, per-entry backoff, fix docstring.
   Effort: **M**.
6. **Decouple the QR journey from live AI** (F-08) — cached/precomputed story, ≤2 s inline budget.
   Effort: **M**.
7. **Enforce API scopes + console auth hygiene** (F-09, F-10) — scope permission class now;
   `session.cycle_key()` + rate limit; OIDC landing tracked separately (its settings half is the
   security agent's — coordinate, don't duplicate). Effort: **M**.
8. **REQ-26 index & query pass** (F-12, F-18) — the three missing indexes, de-N+1 the FDA export,
   bound its memory. Effort: **M**.
9. **Multi-tenant portal + Flutter parity** (F-11, F-15) (historical — F-15 targeted the Flutter client deleted per DEC-L24) — tenant-aware QR routing, `X-Tenant` in
   `ApiClient`, 4xx dead-lettering in `SyncQueue`. Effort: **M**.
10. **Contract & test hardening** (F-16, F-17 + gaps) — OpenAPI auth extension + FDASpreadsheetView
    schema entry, consolidate the two hash modules, and add the missing suites: tenant isolation,
    concurrent ingest/idempotency, outbox dispatch, trust, recall, portal journey, and the
    historical Flutter sync queue suite (superseded — the client is deleted per DEC-L24). Effort: **M**.

## What is solid

- **Domain core** — `apps/traceability/domain/catalog.py` (20 CTE types with stage semantics and
  conservation flags) and `domain/events.py` validation (KDE presence, timestamps, lot refs,
  negative qty, transformation tolerance) are clean, pure, framework-free, and thoroughly tested
  (`tests/test_domain_events.py`).
- **Hash chain design** — canonical JSON + prev-link + genesis is correct and tamper-evident;
  `tests/test_domain_hashing.py` proves tamper detection (the problem is only concurrency, F-02).
- **FDA exporter honesty policy** — "blank rather than fabricated" is enforced by code and by
  tests (`tests/test_compliance.py:164` unmapped columns are blank; exact-tab/header test).
- **Machine credentials** — salted PBKDF2 (200k) + constant-time compare + public prefix lookup +
  one-time secret reveal (`apps/identity/models.py:108-129`) is a textbook-correct design.
- **Odoo bridge mapping** — pure Python, one handler per SFT-04 §5 row, document-derived
  idempotency keys, and per-handler contract tests (`tests/test_bridge_mapping.py`) — the cleanest
  bounded-context boundary in the codebase (hexagonal port in `interop/adapters/ledger.py` too).
- **AI honesty** — `AgentUnavailable` instead of fabricated output, prompt digests only at rest
  (`apps/ai/models.py:25`), live tests gated behind `SOMA_AI_LIVE=1` (`tests/test_ai.py:152-157`).
- **API plumbing** — RFC 9457 problem+json handler and ULID cursor pagination
  (`apps/core/api.py`) are simple and right.
- **Farm RBAC** — `FarmMembership` roles are checked consistently in services *and* views, with
  cross-farm isolation tests (`tests/test_farm.py:84`).
