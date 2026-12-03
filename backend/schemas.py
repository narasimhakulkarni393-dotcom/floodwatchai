"""Pydantic v2 request and response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class DistrictOut(BaseModel):
    id: int
    slug: str
    name_en: str
    name_kn: str
    zone: str
    lat: float
    lon: float
    elevation_m: float

    model_config = {"from_attributes": True}


class RiskSnapshotOut(BaseModel):
    district_slug: str
    district_name_en: str
    district_name_kn: str
    zone: str
    probability: float
    level: Literal["Low", "Medium", "High"]
    created_at: datetime
    features: dict | None = None  # inputs the model saw (rainfall windows, soil moisture...)


class LocationIn(BaseModel):
    district_slug: str | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    label: str = Field(default="Primary", max_length=80)
    is_primary: bool = True


class LocationOut(BaseModel):
    id: int
    district_slug: str
    district_name_en: str
    district_name_kn: str
    label: str
    lat: float
    lon: float
    is_primary: bool


class PreferencesIn(BaseModel):
    min_level: Literal["Low", "Medium", "High"] = "Medium"
    email_enabled: bool = True
    cooldown_hours: int = Field(default=6, ge=1, le=72)


class PreferencesOut(PreferencesIn):
    unsubscribed: bool


class UserProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=120)
    language: Literal["en", "kn"] | None = None


class UserOut(BaseModel):
    id: int
    email: str
    display_name: str
    email_verified: bool
    language: str
    locations: list[LocationOut] = []
    preference: PreferencesOut | None = None


class PredictRequest(BaseModel):
    district_slug: str
    rainfall_now_mm: float = Field(ge=0)
    rainfall_24h_mm: float = Field(ge=0)
    rainfall_48h_mm: float = Field(ge=0)
    rainfall_72h_mm: float = Field(ge=0)
    rainfall_7d_mm: float = Field(ge=0)
    rainfall_intensity_max_mmh: float = Field(ge=0)
    soil_moisture: float = Field(ge=0, le=1.0)
    temperature_c: float
    humidity_pct: float = Field(ge=0, le=100)
    month: int = Field(ge=1, le=12)
    upstream_reservoir_signal: float = Field(default=0.0, ge=0, le=1.0)


class PredictResponse(BaseModel):
    district_slug: str
    probability: float
    level: Literal["Low", "Medium", "High"]


class AlertLogOut(BaseModel):
    id: int
    district_slug: str
    level: str
    channel: str
    status: str
    created_at: datetime
