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
