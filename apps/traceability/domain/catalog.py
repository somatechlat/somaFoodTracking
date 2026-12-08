# SPDX-License-Identifier: Apache-2.0
"""CTE/KDE catalog — the canonical FoodTraze model (SFT-06 §3).

Each CTE type declares its required KDEs (baseline profile; compliance packs may
tighten/extend per tenant — FR-SFT-02). Cannabis seed-to-sale stage semantics are
an overlay on these types (SFT-06 §6), never a parallel catalog.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CTEType:
    name: str
    stage: str  # producer | processor | logistics | export_import | consumer
    label: str
    required_kdes: tuple[str, ...] = field(default_factory=tuple)
    conserves_quantity: bool = False  # transformation CTEs (FR-SFT-05)


_CTE = [
    # Producer (FoodTraze plant/field cycle)
    CTEType(
        "planting",
        "producer",
        "Planting",
        ("farm_location", "crop_type", "crop_variety", "field_id", "planting_date"),
    ),
    CTEType(
        "irrigation",
        "producer",
        "Irrigation",
        ("irrigation_method", "water_source", "irrigation_date", "water_quantity"),
    ),
    CTEType(
        "input_application",
        "producer",
        "Input Application",
        ("input_type", "product_name", "application_date", "quantity_applied"),
    ),
    CTEType(
        "agronomic_activity",
        "producer",
        "Agronomic Activity",
        ("activity_date", "field_id", "operation", "performed_by"),
    ),
    CTEType(
        "harvest",
        "producer",
        "Harvest",
        ("harvest_date", "harvest_quantity", "batch_id", "harvest_location"),
    ),
    # Processor
    CTEType(
        "product_receiving",
        "processor",
        "Product Receiving",
        ("source_batch", "supplier_name", "receiving_date", "quantity_received"),
    ),
    CTEType(
        "cooling",
        "processor",
        "Cooling",
        ("cooling_date", "cooling_location", "temperature_c", "duration_hours"),
        conserves_quantity=True,
    ),
    CTEType(
        "quality_inspection",
        "processor",
        "Quality Inspection",
        ("inspection_date", "quality_status", "test_results", "inspector_name"),
    ),
    CTEType(
        "processing",
        "processor",
        "Processing",
        ("processing_method", "processing_date", "input_batch", "output_batch"),
        conserves_quantity=True,
    ),
    CTEType(
        "packaging",
        "processor",
        "Packaging",
        ("packaging_date", "packaging_type", "product_lot_number", "quantity_packed"),
    ),
    CTEType(
        "repack",
        "processor",
        "Repackaging",
        ("repack_date", "input_batch", "output_batch", "quantity_repacked"),
        conserves_quantity=True,
    ),
    # Logistics
    CTEType(
        "shipment_dispatch",
        "logistics",
        "Shipment Dispatch",
        (
            "shipment_id",
            "dispatch_datetime",
            "dispatch_location",
            "batch",
            "quantity",
            "unit",
            "carrier",
            "destination",
        ),
    ),
    CTEType(
        "transportation",
        "logistics",
        "Transportation & Transit",
        (
            "shipment_id",
            "vehicle_id",
            "origin",
            "destination",
            "route",
            "departure_datetime",
            "status",
        ),
    ),
    CTEType(
        "transfer_of_custody",
        "logistics",
        "Transfer of Custody",
        (
            "shipment_id",
            "transferring_org",
            "receiving_org",
            "handover_datetime",
            "handover_location",
            "batch",
            "quantity",
            "custody_confirmation",
        ),
    ),
    CTEType(
        "warehouse_receiving",
        "logistics",
        "Warehouse Receiving",
        (
            "shipment_id",
            "warehouse_location",
            "receiving_datetime",
            "dispatch_reference",
            "batch",
            "quantity",
            "inspection_status",
        ),
    ),
    CTEType(
        "delivery_confirmation",
        "logistics",
        "Delivery Confirmation",
        (
            "shipment_id",
            "delivery_datetime",
            "delivery_location",
            "receiver_org",
            "batch",
            "quantity_delivered",
            "proof_of_delivery_reference",
            "status",
        ),
    ),
    # Export / import
    CTEType(
        "export_prep",
        "export_import",
        "Export Consignment Preparation",
        (
            "consignment_id",
            "product_name",
            "gtin",
            "source_batch",
            "export_quantity",
            "country_of_origin",
            "exporter_id",
        ),
    ),
    CTEType(
        "customs_clearance",
        "export_import",
        "Customs Clearance",
        ("customs_declaration_reference", "clearance_date", "country", "hs_code", "status"),
    ),
    CTEType(
        "import_receiving",
        "export_import",
        "Import Receiving",
        (
            "import_consignment_id",
            "receiving_date",
            "receiving_facility",
            "source_shipment",
            "batch",
            "quantity",
            "inspection_status",
        ),
    ),
    # Odoo bridge custom event types (SFT-04 §5)
    CTEType(
        "reconciliation", "logistics", "Inventory Reconciliation", ("delta", "reason", "location")
    ),
    CTEType(
        "lot_creation",
        "processor",
        "Lot Creation",
        ("lot_name", "product_name", "supplier_lot_ref"),
    ),
    CTEType("retail_sale", "consumer", "Retail Sale", ("store", "quantity", "sale_datetime")),
]

CTE_TYPES: dict[str, CTEType] = {cte.name: cte for cte in _CTE}

# CTE types whose input/output quantities must balance within tolerance (FR-SFT-05).
CONSERVATION_CTE_TYPES = frozenset(cte.name for cte in _CTE if cte.conserves_quantity)

# CTE types that represent a transfer of custody to another organization.
TRANSFER_CTE_TYPES = frozenset(
    {"shipment_dispatch", "transfer_of_custody", "delivery_confirmation"}
)


def kde_profile() -> list[dict]:
    """Machine-readable profile for the Configuration API (SFT-07 §3)."""
    return [
        {
            "cte_type": cte.name,
            "stage": cte.stage,
            "label": cte.label,
            "required_kdes": list(cte.required_kdes),
            "conserves_quantity": cte.conserves_quantity,
        }
        for cte in _CTE
    ]
