# SPDX-License-Identifier: Apache-2.0
"""SRI-aligned industry verticals (docs/31 §1.2 master catalog, frozen keys).

The 28 catalog keys as used by the tenant wizard ("industry" step) and the
provisioning engine. Keys are frozen (`lower_snake_case`, docs/31 §1.3).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Vertical:
    key: str
    name: str
    code: str = ""  # SRI CIIU code where verified (docs/31 §1.1)


VERTICALS: tuple[Vertical, ...] = (
    Vertical("agriculture", "Agriculture & horticulture", "A01"),
    Vertical("livestock", "Livestock & animal production", "A02"),
    Vertical("aquaculture_fishing", "Fishing & aquaculture", "A03"),
    Vertical("mining_quarrying", "Mining & quarrying", "B"),
    Vertical("oil_gas", "Petroleum & gas", "B06"),
    Vertical("agri_processing", "Agri-processing (primary transformation)", "C10"),
    Vertical("food_beverage_manufacturing", "Food & beverage manufacturing", "C10-C11"),
    Vertical("manufacturing_general", "General manufacturing, non-food", "C"),
    Vertical("energy_utilities", "Energy & utilities", "D"),
    Vertical("construction", "Construction", "F"),
    Vertical("food_retail", "Food retail", "G47"),
    Vertical("retail_general", "General retail, non-food", "G"),
    Vertical("automotive", "Automotive & vehicle services", "G45"),
    Vertical("wholesale_distribution", "Wholesale & distribution", "G46"),
    Vertical("direct_to_consumer", "Direct-to-consumer commerce", "G47-G49"),
    Vertical("transport_logistics", "Transport & logistics, freight", "H49-H52"),
    Vertical("passenger_transport", "Passenger transport", "H49"),
    Vertical("restaurant", "Restaurant & food service", "I56"),
    Vertical("hotel", "Hotel & lodging", "I55"),
    Vertical("tourism_services", "Tourism services", "N79"),
    Vertical("professional_services", "Professional & technical services", "M"),
    Vertical("education", "Education & training", "P85"),
    Vertical("health", "Health & human services", "Q86"),
    Vertical("technology", "Technology & information services", "J62-J63"),
    Vertical("financial_insurance", "Financial & insurance services", "K"),
    Vertical("real_estate", "Real estate", "L68"),
    Vertical("entertainment", "Entertainment, recreation & culture", "R"),
    Vertical("services", "Other services, generic fallback", "S"),
)

VERTICAL_BY_KEY: dict[str, Vertical] = {v.key: v for v in VERTICALS}


def vertical_name(key: str) -> str:
    """Display name of a vertical key ('' when unknown — never invented)."""
    spec = VERTICAL_BY_KEY.get(key)
    return spec.name if spec is not None else ""
