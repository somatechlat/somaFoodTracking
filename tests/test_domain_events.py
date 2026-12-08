# SPDX-License-Identifier: Apache-2.0
"""Domain tests — CTE/KDE validation (SFT-06 §3/§5, FR-SFT-01..05). Pure, no DB."""
from __future__ import annotations

from datetime import UTC, datetime

from apps.traceability.domain.catalog import (
    CONSERVATION_CTE_TYPES,
    CTE_TYPES,
    kde_profile,
)
from apps.traceability.domain.events import EventEnvelope, validate_envelope

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)


def envelope(**overrides) -> EventEnvelope:
    base = {
        "tenant_slug": "t",
        "cte_type": "harvest",
        "occurred_at": "2026-12-04T10:00:00Z",
        "kdes": {
            "harvest_date": "2026-12-04",
            "harvest_quantity": "1200",
            "batch_id": "LOT-1",
            "harvest_location": "Block 7",
        },
        "outputs": ({"lot_ref": "LOT-1", "qty": 1200, "uom": "kg"},),
    }
    base.update(overrides)
    return EventEnvelope(**base)


class TestCatalog:
    def test_catalog_covers_all_stages(self):
        stages = {cte.stage for cte in CTE_TYPES.values()}
        assert {"producer", "processor", "logistics", "export_import"} <= stages

    def test_kde_profile_is_machine_readable(self):
        profile = kde_profile()
        assert len(profile) == len(CTE_TYPES)
        for row in profile:
            assert set(row) == {"cte_type", "stage", "label", "required_kdes", "conserves_quantity"}

    def test_processing_conserves_quantity(self):
        assert "processing" in CONSERVATION_CTE_TYPES
        assert "harvest" not in CONSERVATION_CTE_TYPES


class TestValidation:
    def test_valid_envelope_passes(self):
        result = validate_envelope(envelope(), now=NOW)
        assert result.ok
        assert result.errors == ()

    def test_unknown_cte_type_rejected(self):
        result = validate_envelope(envelope(cte_type="teleportation"), now=NOW)
        assert not result.ok
        assert result.errors[0].code == "unknown_cte_type"

    def test_missing_kde_rejected(self):
        env = envelope(kdes={"harvest_date": "2026-12-04"})
        result = validate_envelope(env, now=NOW)
        codes = {e.code for e in result.errors}
        assert codes == {"missing_kde"}
        assert len(result.errors) == 3  # harvest_quantity, batch_id, harvest_location

    def test_future_timestamp_rejected(self):
        env = envelope(occurred_at="2026-12-05T10:00:00Z")
        result = validate_envelope(env, now=NOW)
        assert result.errors[0].code == "future_timestamp"

    def test_late_event_warns_but_passes(self):
        env = envelope(occurred_at="2026-11-20T10:00:00Z")
        result = validate_envelope(env, now=NOW, late_skew_hours=72)
        assert result.ok
        assert result.warnings[0].code == "late_event"

    def test_negative_quantity_rejected(self):
        env = envelope(outputs=({"lot_ref": "LOT-1", "qty": -5},))
        result = validate_envelope(env, now=NOW)
        assert any(e.code == "negative_quantity" for e in result.errors)

    def test_transformation_conservation_tolerance(self):
        env = envelope(
            cte_type="processing",
            kdes={
                "processing_method": "milling",
                "processing_date": "2026-12-04",
                "input_batch": "IN-1",
                "output_batch": "OUT-1",
            },
            inputs=({"lot_ref": "IN-1", "qty": 1000, "uom": "kg"},),
            outputs=({"lot_ref": "OUT-1", "qty": 800, "uom": "kg"},),
        )
        result = validate_envelope(env, now=NOW, tolerance_pct=0.5)
        assert any(e.code == "quantity_imbalance" for e in result.errors)

        # Within tolerance (0.4% loss)
        env_ok = envelope(
            cte_type="processing",
            kdes={
                "processing_method": "milling",
                "processing_date": "2026-12-04",
                "input_batch": "IN-1",
                "output_batch": "OUT-1",
            },
            inputs=({"lot_ref": "IN-1", "qty": 1000, "uom": "kg"},),
            outputs=({"lot_ref": "OUT-1", "qty": 996, "uom": "kg"},),
        )
        assert validate_envelope(env_ok, now=NOW, tolerance_pct=0.5).ok

    def test_missing_lot_ref_rejected(self):
        env = envelope(outputs=({"qty": 10},))
        result = validate_envelope(env, now=NOW)
        assert any(e.code == "missing_lot_reference" for e in result.errors)
