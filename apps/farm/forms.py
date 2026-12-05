# SPDX-License-Identifier: Apache-2.0
"""Farm console forms."""
from __future__ import annotations

from django import forms

from apps.directory.models import Facility, PersonRole, Resource
from apps.farm.models import Crop

ACTIVITY_CHOICES = [
    ("fertilize", "Fertilize"),
    ("irrigate", "Irrigate"),
    ("spray", "Spray / pest control"),
    ("harvest", "Harvest"),
]


class LoginForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput)


class CropForm(forms.ModelForm):
    class Meta:
        model = Crop
        fields = ["facility", "crop_type", "variety", "lot_ref", "planting_date",
                  "expected_harvest_date", "quantity_planted", "unit", "area_hectares",
                  "responsible"]
        widgets = {
            "planting_date": forms.DateInput(attrs={"type": "date"}),
            "expected_harvest_date": forms.DateInput(attrs={"type": "date"}),
        }


class ActivityForm(forms.Form):
    kind = forms.ChoiceField(choices=ACTIVITY_CHOICES)
    when = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    product_name = forms.CharField(max_length=200, required=False,
                                   help_text="Fertilizer / pesticide product")
    quantity = forms.CharField(max_length=32, required=False)
    method = forms.CharField(max_length=64, required=False,
                             help_text="Irrigation method (drip, sprinkler…)")
    water_source = forms.CharField(max_length=100, required=False)
    water_quantity = forms.CharField(max_length=32, required=False)
    notes = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)
    # Double-submit identity (architect F-20): one rendered form = one activity.
    # A browser retry/double-click replays the SAME key instead of silently
    # collapsing two real same-day sprays into one event.
    submission_id = forms.CharField(widget=forms.HiddenInput, required=False)


class SectorForm(forms.Form):
    """Create a farm sector/zone (master data)."""
    name = forms.CharField(max_length=200)
    code = forms.CharField(max_length=64, required=False)
    description = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)


class ParcelForm(forms.Form):
    """Create a land parcel (master data). Coordinates are set on the map."""
    name = forms.CharField(max_length=200)
    code = forms.CharField(max_length=64, required=False)
    sector = forms.ModelChoiceField(queryset=None)
    area_hectares = forms.DecimalField(max_digits=12, decimal_places=4, required=False)
    soil_type = forms.CharField(max_length=64, required=False)
    water_source = forms.CharField(max_length=100, required=False)

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.directory.models import Sector

        self.fields["sector"].queryset = Sector.objects.filter(
            organization=organization, is_active=True)


class PersonnelForm(forms.Form):
    """Register a person (master data)."""
    full_name = forms.CharField(max_length=200)
    employee_code = forms.CharField(max_length=64, required=False)
    role = forms.ModelChoiceField(queryset=PersonRole.objects.all(), required=False)
    phone = forms.CharField(max_length=40, required=False)
    email = forms.EmailField(required=False)


class ResourceForm(forms.Form):
    """Register a resource (master data)."""
    name = forms.CharField(max_length=200)
    code = forms.CharField(max_length=64, required=False)
    category = forms.ChoiceField(choices=Resource.CATEGORY_CHOICES, required=False)
    status = forms.ChoiceField(choices=Resource.STATUS_CHOICES, required=False)
    facility = forms.ModelChoiceField(queryset=None, required=False)
    notes = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["facility"].queryset = Facility.objects.filter(
            organization=organization, is_active=True)


class SensorForm(forms.Form):
    """Register a field sensor (device) on a section — master data first."""

    external_id = forms.CharField(
        max_length=128, label="Device ID (hardware EUI)",
        help_text="The device's unique hardware id, e.g. eui-0004a30b001c0530")
    name = forms.CharField(max_length=160, label="Sensor name")
    sensor_type = forms.ChoiceField(choices=[], label="Metric it measures")
    facility = forms.ModelChoiceField(
        queryset=None, required=False, label="Section (planting area)")

    def __init__(self, *args, organization=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.sensors.models import SensorType

        self.fields["sensor_type"].choices = [
            (t.metric_key, f"{t.name} ({t.unit})")
            for t in SensorType.objects.filter(is_active=True)]
        self.fields["facility"].queryset = Facility.objects.filter(
            organization=organization, is_active=True)
