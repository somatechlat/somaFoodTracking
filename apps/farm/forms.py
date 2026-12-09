# SPDX-License-Identifier: Apache-2.0
"""Farm console forms."""
from __future__ import annotations

from typing import cast

from django import forms

from apps.catalog.models import InputMaterial
from apps.directory.area_types import AREA_TYPE_CHOICES
from apps.directory.models import Facility, Organization, PersonRole, Resource
from apps.farm.models import Crop
from apps.sensors.models import SensorType

ACTIVITY_CHOICES = [
    ("fertilize", "Fertilize"),
    ("irrigate", "Irrigate"),
    ("spray", "Spray / pest control"),
    ("harvest", "Harvest"),
]


class FarmForm(forms.Form):
    """Create/edit a farm (Organization) — the Farms screen (FR-SFT-114)."""

    name = forms.CharField(max_length=200, label="Farm name")
    kind = forms.ChoiceField(choices=Organization.KIND_CHOICES, label="Kind", initial="farm")
    description = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 2}), required=False, label="Description"
    )


class LoginForm(forms.Form):
    username = forms.CharField(max_length=150, label="Username")
    password = forms.CharField(widget=forms.PasswordInput, label="Password")


class CropForm(forms.ModelForm):
    class Meta:
        model = Crop
        fields = [
            "facility",
            "crop_type",
            "variety",
            "lot_ref",
            "planting_date",
            "expected_harvest_date",
            "quantity_planted",
            "unit",
            "area_hectares",
            "responsible",
        ]
        widgets = {
            "planting_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "expected_harvest_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }
        labels = {
            "facility": "Section (planting area)",
            "crop_type": "Crop type",
            "variety": "Variety",
            "lot_ref": "Lot reference",
            "planting_date": "Planting date",
            "expected_harvest_date": "Expected harvest date",
            "quantity_planted": "Quantity planted",
            "unit": "Unit",
            "area_hectares": "Area (hectares)",
            "responsible": "Responsible person",
        }
        help_texts = {
            "variety": "Optional cultivar or variety name",
            "quantity_planted": "How much was planted, in the unit below",
            "area_hectares": "Optional — planted area in hectares",
        }


class ActivityForm(forms.Form):
    kind = forms.ChoiceField(choices=ACTIVITY_CHOICES, label="Activity")
    when = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), label="Date"
    )
    product_name = forms.CharField(
        max_length=200,
        required=False,
        label="Product name",
        help_text="Fertilizer / pesticide product",
    )
    quantity = forms.CharField(max_length=32, required=False, label="Quantity")
    method = forms.CharField(
        max_length=64,
        required=False,
        label="Method",
        help_text="Irrigation method (drip, sprinkler…)",
    )
    water_source = forms.CharField(max_length=100, required=False, label="Water source")
    water_quantity = forms.CharField(max_length=32, required=False, label="Water quantity")
    notes = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False, label="Notes")
    # Double-submit identity (architect F-20): one rendered form = one activity.
    # A browser retry/double-click replays the SAME key instead of silently
    # collapsing two real same-day sprays into one event.
    submission_id = forms.CharField(widget=forms.HiddenInput, required=False, label="Submission id")


class SectorForm(forms.Form):
    """Create a farm sector/zone (master data)."""

    name = forms.CharField(max_length=200, label="Sector name")
    code = forms.CharField(
        max_length=64, required=False, label="Code", help_text="Optional short code, e.g. N1"
    )
    description = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 2}), required=False, label="Description"
    )

    def __init__(self, *args, **kwargs):
        # Distinct auto_id so its labels never collide with ParcelForm's on the
        # land page (both have a "name"/"code" field).
        super().__init__(*args, auto_id="id_sector_%s", **kwargs)


class ParcelForm(forms.Form):
    """Create a land parcel (master data). Coordinates are set on the map."""

    name = forms.CharField(max_length=200, label="Parcel name")
    code = forms.CharField(max_length=64, required=False, label="Code")
    area_type = forms.ChoiceField(
        choices=AREA_TYPE_CHOICES,
        label="Area type",
        initial="crop",
        required=False,
        help_text="Colours the map — defaults to Crop area",
    )
    sector = forms.ModelChoiceField(queryset=None, label="Sector")
    area_hectares = forms.DecimalField(
        max_digits=12,
        decimal_places=4,
        required=False,
        label="Area (hectares)",
        help_text="Optional — computed when you draw the boundary",
    )
    soil_type = forms.CharField(max_length=64, required=False, label="Soil type")
    water_source = forms.CharField(max_length=100, required=False, label="Water source")

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, auto_id="id_parcel_%s", **kwargs)
        from apps.directory.models import Sector

        cast(forms.ModelChoiceField, self.fields["sector"]).queryset = Sector.objects.filter(
            organization=organization, is_active=True
        )


class PersonnelForm(forms.Form):
    """Register a person (master data)."""

    full_name = forms.CharField(max_length=200, label="Full name")
    employee_code = forms.CharField(max_length=64, required=False, label="Employee code")
    role = forms.ModelChoiceField(queryset=PersonRole.objects.all(), required=False, label="Role")
    phone = forms.CharField(max_length=40, required=False, label="Phone")
    email = forms.EmailField(required=False, label="Email")


class RoleForm(forms.ModelForm):
    """Create/edit a person role in the role catalog (master data)."""

    class Meta:
        model = PersonRole
        fields = ["code", "name", "description"]
        labels = {"code": "Code", "name": "Role name", "description": "Description"}

    def __init__(self, *args, **kwargs):
        # Distinct auto_id: the People page also renders PersonnelForm controls.
        super().__init__(*args, auto_id="id_role_%s", **kwargs)


class InputMaterialForm(forms.ModelForm):
    """Create/edit an input material in the global agronomy catalog (master data)."""

    class Meta:
        model = InputMaterial
        fields = ["code", "name", "system", "role", "materials", "application", "uom", "source"]
        labels = {
            "code": "Code",
            "name": "Material name",
            "system": "System",
            "role": "Role",
            "materials": "Materials / ingredients",
            "application": "Application",
            "uom": "Unit",
            "source": "Source",
        }

    def __init__(self, *args, **kwargs):
        # Distinct auto_id: the Inputs page also renders InputStockForm controls.
        super().__init__(*args, auto_id="id_mat_%s", **kwargs)


class SensorTypeForm(forms.ModelForm):
    """Create/edit a sensor metric in the sensor type catalog (master data)."""

    class Meta:
        model = SensorType
        fields = ["code", "name", "metric_key", "unit", "description"]
        labels = {
            "code": "Code",
            "name": "Metric name",
            "metric_key": "Metric key",
            "unit": "Unit",
            "description": "Description",
        }

    def __init__(self, *args, **kwargs):
        # Distinct auto_id: the Sensors page also renders SensorForm controls.
        super().__init__(*args, auto_id="id_metric_%s", **kwargs)


class ResourceForm(forms.Form):
    """Register a resource (master data)."""

    name = forms.CharField(max_length=200, label="Resource name")
    code = forms.CharField(max_length=64, required=False, label="Code")
    category = forms.ChoiceField(
        choices=Resource.CATEGORY_CHOICES, required=False, label="Category"
    )
    status = forms.ChoiceField(choices=Resource.STATUS_CHOICES, required=False, label="Status")
    facility = forms.ModelChoiceField(queryset=None, required=False, label="Based at (section)")
    notes = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False, label="Notes")

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        cast(forms.ModelChoiceField, self.fields["facility"]).queryset = Facility.objects.filter(
            organization=organization, is_active=True
        )


class CropEditForm(forms.Form):
    """Edit a crop season record (soft-deletable master data).

    The lot reference is immutable after registration — it is the traceability
    identity (Lot key + planting CTE idempotency key), just like a sensor's
    hardware id. A crop is soft-deleted with a reason, never re-identified.
    """

    facility = forms.ModelChoiceField(queryset=None, label="Section (planting area)")
    crop_type = forms.CharField(max_length=64, label="Crop type")
    variety = forms.CharField(max_length=100, required=False, label="Variety")
    planting_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), label="Planting date"
    )
    expected_harvest_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        required=False,
        label="Expected harvest date",
    )
    quantity_planted = forms.DecimalField(
        max_digits=12, decimal_places=2, required=False, label="Quantity planted"
    )
    unit = forms.CharField(max_length=16, required=False, label="Unit")
    area_hectares = forms.DecimalField(
        max_digits=10, decimal_places=2, required=False, label="Area (hectares)"
    )
    responsible = forms.ModelChoiceField(queryset=None, required=False, label="Responsible person")

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.directory.models import Personnel

        cast(forms.ModelChoiceField, self.fields["facility"]).queryset = Facility.objects.filter(
            organization=organization, is_active=True
        )
        cast(forms.ModelChoiceField, self.fields["responsible"]).queryset = (
            Personnel.objects.filter(organization=organization, is_active=True)
        )


class InputStockForm(forms.Form):
    """Create/edit stock of a catalog input held at a farm (master data).

    The material itself belongs to the global, built-in input catalog (not
    per-org); this form records the per-farm stock of one such material.
    """

    material = forms.ModelChoiceField(queryset=None, label="Input material")
    facility = forms.ModelChoiceField(queryset=None, required=False, label="Stored at (section)")
    quantity = forms.DecimalField(max_digits=14, decimal_places=3, min_value=0, label="Quantity")
    uom = forms.CharField(max_length=16, label="Unit", help_text="e.g. kg, L")

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.catalog.models import InputMaterial

        cast(forms.ModelChoiceField, self.fields["material"]).queryset = InputMaterial.objects.all()
        cast(forms.ModelChoiceField, self.fields["facility"]).queryset = Facility.objects.filter(
            organization=organization, is_active=True
        )


class SensorEditForm(forms.Form):
    """Edit an installed sensor: name, placement and status.

    The hardware device id is immutable after registration (it is the identity
    used by real device pushes), and the metric it measures is fixed by the
    probe — so neither is editable here.
    """

    name = forms.CharField(max_length=160, label="Sensor name")
    facility = forms.ModelChoiceField(
        queryset=None, required=False, label="Section (planting area)"
    )
    status = forms.ChoiceField(choices=[], label="Status")

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.sensors.models import Sensor

        cast(forms.ChoiceField, self.fields["status"]).choices = Sensor.STATUS_CHOICES
        cast(forms.ModelChoiceField, self.fields["facility"]).queryset = Facility.objects.filter(
            organization=organization, is_active=True
        )


class SensorForm(forms.Form):
    """Register a field sensor (device) on a section — master data first."""

    external_id = forms.CharField(
        max_length=128,
        label="Device ID (hardware EUI)",
        help_text="The device's unique hardware id, e.g. eui-0004a30b001c0530",
    )
    name = forms.CharField(max_length=160, label="Sensor name")
    sensor_type = forms.ChoiceField(choices=[], label="Metric it measures")
    facility = forms.ModelChoiceField(
        queryset=None,
        required=False,
        label="Section (planting area)",
        help_text="Optional — the section where the device is installed",
    )

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.sensors.models import SensorType

        cast(forms.ChoiceField, self.fields["sensor_type"]).choices = [
            (t.metric_key, f"{t.name} ({t.unit})")
            for t in SensorType.objects.filter(is_active=True)
        ]
        cast(forms.ModelChoiceField, self.fields["facility"]).queryset = Facility.objects.filter(
            organization=organization, is_active=True
        )
