# A2A Claims — SomaFoodTracking

Format: `PATH | AGENT | SESSION | SINCE | STATUS( ACTIVE | DONE | RELEASED ) | NOTE`
Append-only. Never delete other agents' entries.

| Path | Agent | Since | Status | Note |
|---|---|---|---|---|
| docs/ | MiMoCode (this session) | 2026-12-04 | DONE | ISO doc set SFT-00..13 + ADR-001..004 complete |
| foodtraze-network/ (runtime fixes) | MiMoCode (this session) | 2026-12-04 | DONE | LOCAL-FIXES.md: binaries, registerEnroll port, networkDown org4/5 cleanup |
| scripts/ | MiMoCode (this session) | 2026-12-04 | DONE | setup-fabric-binaries-darwin.sh |
| somafoodtracking/ apps/ tests/ schemas/ (Django scaffold) | MiMoCode (this session) | 2026-12-04 | ACTIVE | P1/P2 vertical slice: core+traceability+catalog+directory |
| ../odoo_saas_ecuador/ | MiMo Code (parallel audit agent) | 2026-12-04 | ACTIVE | READ-ONLY for this session; audit findings feed SFT-04 §8 (OI-05) |
- 2026-12-05 · orchestrator · CLAIMS: docs/plans/*, docs/09,14,15,16,17, apps/{core,identity,traceability,ai,farm,interop,portal,compliance}/ (wave-1 fixes F-09..F-22)
- 2026-12-05 · agent-POLICY · CLAIMS: docs/ (new policy docs), scripts/backup*, .github/workflows/ci.yml
- 2026-12-05 · agent-GS1 · CLAIMS: apps/gs1/ (new), tests/test_gs1*, docs section for GS1
- 2026-12-05 · agent-FLUTTER · CLAIMS: somaflutter/
- 2026-12-05 · MiMoCode (SFT) · CLAIMS: apps/sensors/ (new), apps/directory/models+migrations, apps/farm/{views,ui,land.html}, apps/identity/permissions, tests/test_sensor_capture.py (map + native sensor capture, commit c0d3e9b)
- 2026-12-05 · MiMoCode (SFT) · CLAIMS (next): apps/farm/sensor UI + read modal, apps/interop/voyant connector, docs/INTEGRATION_SOMAFOOD (SomaFood<->Voyant)
- 2026-12-07 · subagent-MiMo (OpenAgri research) · CLAIMS: docs/plans/2026-12-07-openagri-algorithm-reference.md (new), docs/plans/2026-12-07-openagri-integration-plan.md (banner only) — READ-ONLY elsewhere
- 2026-12-07 · MiMo-SFT · CLAIMS: apps/farm/{views,forms,ui}, apps/sensors/*, apps/pos/*, apps/core/api.py, apps/ai/api/views.py, apps/gs1/views.py, apps/traceability/{models.py,api/views.py}, apps/compliance/fda_export.py, apps/interop/api/views.py, apps/portal/api/views.py, tests/test_farm_crud.py, docs/28_FEATURES_TO_IMPLEMENT.md, docs/27_HR_LABOUR_COMPLIANCE_PACKS.md (P0 CRUD + quality-gate wave)
- 2026-12-07 · MiMo-SFT · CLAIMS (P1 MAP): apps/directory/{models.py,area_types.py,migrations/}, apps/farm/{views.py,forms.py,templates/farm/land.html}, tests/test_area_types.py, tests/test_farm_crud.py — typed colour-coded areas on one map (MAP-1..4)

- 2026-12-07 · MiMo-SFT · CLAIM (P2 + real-data + crop-packs): apps/directory/sri.py, apps/core/management/commands/**, apps/farm/views.py (farms_registry), apps/farm/templates/farm/farms.html, tests/test_farm_management.py, docs/29_* (ISO crop packs). apps/farm CRUD templates delegated to sub-agent same session. ACTIVE until P6 done.
- 2026-12-08 · MiMo-SFT · CLAIM (cannabis wave + REQ-13): apps/agri/** (cannabis pack + services), docs/29_CROP_PROCESS_PACKS.md, docs/plans/2026-12-08-cannabis-process-chains-benchmark-research.md (new), docs/30_CANNABIS_* (new, when written), apps/traceability/domain/catalog.py (REQ-13 cooling CTE only), docs/06_DATA_MODEL_CTE_KDE.md (GAP rows only), docs/14_RFP_ISO_BENCHMARK.md (REQ-13 row only), tests/test_crop_packs.py. ACTIVE until the cannabis wave + commit land.
- 2026-12-08 · subagent-MiMo (regulation+lab research) · CLAIMS: docs/plans/2026-12-08-cannabis-regulation-and-lab-research.md (new) — READ-ONLY elsewhere
- 2026-12-08 · MiMo-SFT · CLAIM (docs/31 full re-land v1.4→v1.8 + docs/35 work board): docs/31_INDUSTRY_CAPABILITY_MATRIX.md (sole writer until v1.8 lands — concurrent writers caused content loss; coordinate via INBOX before touching), docs/35_MODULE_WORK_REGISTRATION.md (new). Do NOT touch docs/32*, docs/33*, docs/34* (other agents).
- 2026-12-08 · subagent-MiMo (WAVE 2 sysadmin wizard + provisioning) · CLAIMS: apps/agri/**, apps/farm/**, apps/directory/**, apps/core/** (+ their migrations), tests/test_provision_company.py, tests/test_wizard*.py, docs/34_OWNER_DECISIONS_AND_SCOPE_FREEZE.md (ONLY §6 rows 7/8/9 + one v1.4 revision-history row — lead-authorized exception to the docs/34 claim above). READ-ONLY elsewhere; explicitly NOT touching apps/events/**, docker-compose.yml, somafoodtracking/settings.py, apps/odoo_bridge/**, apps/sensors/**, foodtraze-network/**. ACTIVE until WS-PROD lands.
- 2026-12-08 · WAVE-subagent (SFT-013 fabric chaincode + ledger adapter) · CLAIM: foodtraze-network/**, foodtraze-explorer/**, apps/interop/**, tests/test_ledger*.py, tests/test_foodtraze*.py, docs/foodtraze-network-LOCAL-FIXES.md (append). ACTIVE until R-SFT-013 fixed + real ledger adapter landed. READ-ONLY elsewhere.
- 2026-12-08 · subagent-MiMo (Wave 1 transport foundation) · CLAIM: docker-compose.yml (kafka/minio/vault services only), deploy/** (kafka/minio/vault config, Dockerfile env plumbing), apps/events/** (new Django app: outbox + dispatcher + kafka/minio/vault seams), somafoodtracking/settings.py (one minimal insertion: INSTALLED_APPS + SOMA_EVENTS env config), pyproject.toml + uv.lock (deps), tests/test_events_outbox.py, tests/test_events_integration.py (new). Fenced: no other paths touched; doc updates reported to lead only. ACTIVE until Wave 1 done.
- 2026-12-08 · MiMo-SFT (lead) · CLAIMS: apps/ai/**, apps/portal/views.py, tests/test_ai*.py (AI chat session model DEC-L28: one open chat per tenant+actor, reset-only clearing) — do not edit these paths concurrently
- 2026-12-08 · WAVE-subagent (SFT-013) · STATUS: root cause FOUND (fabric-peer:2.2 Docker client negotiates API 1.25 < engine min 1.40 — captured via foodtraze-network/tools/docker-sock-relay.py); images aligned to Fabric 2.5.16; chaincode `traze` installed+committed on foodtraze-channel; real CreateTraze/ReadTrazeById round-trip proven; apps/interop merkle.py + adapters/ledger.py + adapters/fabric_cli.py + tests/test_ledger_*.py landed. Awaiting shared test DB to run the full serial suite. NOTE to peers: shared test DB (127.0.0.1:5433 test_somafoodtracking) collided with concurrent pytest runs at ~19:05 — please run the suite serially.
