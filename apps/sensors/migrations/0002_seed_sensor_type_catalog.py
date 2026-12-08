# SPDX-License-Identifier: Apache-2.0
"""Seed the SensorType metric catalog (shared keys with Voyant)."""
from django.db import migrations

CATALOG = [
    ("soil-moisture", "Soil moisture", "soil_moisture", "%", "Volumetric soil water content"),
    ("air-temperature", "Air temperature", "air_temperature", "degC", "Ambient air temperature"),
    ("air-humidity", "Air humidity", "air_humidity", "%", "Relative humidity"),
    (
        "soil-temperature",
        "Soil temperature",
        "soil_temperature",
        "degC",
        "Soil temperature at probe depth",
    ),
    ("soil-ph", "Soil pH", "soil_pH", "pH", "Soil acidity/alkalinity"),
    (
        "electrical-conductivity",
        "Electrical conductivity",
        "electrical_conductivity",
        "dS/m",
        "Soil salinity / nutrient load",
    ),
    ("rainfall", "Rainfall", "rainfall", "mm", "Precipitation"),
    ("wind-speed", "Wind speed", "wind_speed", "m/s", "Wind speed"),
    ("light-intensity", "Light intensity", "light_intensity", "umol", "Photosynthetic photon flux"),
    ("leaf-wetness", "Leaf wetness", "leaf_wetness", "%", "Leaf surface wetness"),
]


def seed(apps, schema_editor):
    SensorType = apps.get_model("sensors", "SensorType")
    for code, name, metric_key, unit, description in CATALOG:
        SensorType.objects.get_or_create(
            code=code,
            defaults={
                "name": name,
                "metric_key": metric_key,
                "unit": unit,
                "description": description,
            },
        )


def unseed(apps, schema_editor):
    SensorType = apps.get_model("sensors", "SensorType")
    SensorType.objects.filter(code__in=[c for c, *_ in CATALOG]).delete()


class Migration(migrations.Migration):
    dependencies = [("sensors", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
