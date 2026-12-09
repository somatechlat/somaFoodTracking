# SPDX-License-Identifier: Apache-2.0
"""Farm console views — multi-farm, multi-user crop lifecycle (session auth).

Access model: every view checks the user's `FarmMembership` for the farm in the
URL. Managers/owners create crops and fields; workers log activities; viewers
read. All activity writes real CTE events (farm.services).

Split into feature modules under REQ-QUAL-04 (650-line file cap): the names
below are re-exported here so every existing import path keeps working
(``from apps.farm import views``, ``from apps.farm.views import ...``).
"""
from ._common import _can_manage
from .auth import farm_login, farm_logout
from .crops import crop_create, crop_detail, crops_index
from .dashboard import dashboard
from .detour import farm_detour, farm_detour_back
from .farms import farm_detail, farms_registry
from .inputs import inputs_catalog
from .land import land_registry, parcels
from .people import people_registry
from .resources import resources_registry
from .sensors import sensor_readings_json, sensors_registry
from .sysadmin import sysadmin_wizard, sysadmin_wizard_redirect

__all__ = [
    "_can_manage",
    "crop_create",
    "crop_detail",
    "crops_index",
    "dashboard",
    "farm_detail",
    "farm_detour",
    "farm_detour_back",
    "farm_login",
    "farm_logout",
    "farms_registry",
    "inputs_catalog",
    "land_registry",
    "parcels",
    "people_registry",
    "resources_registry",
    "sensor_readings_json",
    "sensors_registry",
    "sysadmin_wizard",
    "sysadmin_wizard_redirect",
]
