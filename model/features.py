"""Shared feature engineering for training and real-time inference (no train/serve skew)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

FLOOD_ZONES = [
    "coastal",
    "malnad",
    "north_river_basin",
    "urban_flooding",
    "south_interior",
]

NUMERIC_FEATURES = [
    "rainfall_now_mm",
    "rainfall_24h_mm",
    "rainfall_48h_mm",
    "rainfall_72h_mm",
    "rainfall_7d_mm",
    "rainfall_intensity_max_mmh",
    "soil_moisture",
    "temperature_c",
    "humidity_pct",
    "month",
    "is_sw_monsoon",
    "is_ne_monsoon",
    "elevation_m",
    "upstream_reservoir_signal",
]

FEATURE_COLUMNS = NUMERIC_FEATURES + [f"zone_{z}" for z in FLOOD_ZONES]

DEFAULT_IMPUTE_VALUES: dict[str, float] = {
    "rainfall_now_mm": 0.0,
    "rainfall_24h_mm": 0.0,
    "rainfall_48h_mm": 0.0,
    "rainfall_72h_mm": 0.0,
    "rainfall_7d_mm": 0.0,
    "rainfall_intensity_max_mmh": 0.0,
    "soil_moisture": 0.25,
    "temperature_c": 26.0,
    "humidity_pct": 70.0,
    "month": 7.0,
    "elevation_m": 600.0,
    "upstream_reservoir_signal": 0.0,
}


def build_feature_dict(raw: dict[str, Any]) -> dict[str, float]:
    """Validate, impute, and transform a raw weather+district dict into model features."""
    month = int(raw.get("month") or DEFAULT_IMPUTE_VALUES["month"])
    month = max(1, min(12, month))

    features: dict[str, float] = {}
    for col in NUMERIC_FEATURES:
        if col == "month":
            features[col] = float(month)
        elif col == "is_sw_monsoon":
            features[col] = 1.0 if month in (6, 7, 8, 9) else 0.0
        elif col == "is_ne_monsoon":
            features[col] = 1.0 if month in (10, 11) else 0.0
        else:
            val = raw.get(col)
            if val is None or (isinstance(val, float) and np.isnan(val)):
                val = DEFAULT_IMPUTE_VALUES.get(col, 0.0)
            features[col] = float(val)

    zone = str(raw.get("zone", "south_interior")).lower()
    for z in FLOOD_ZONES:
        features[f"zone_{z}"] = 1.0 if zone == z else 0.0

    return features


def build_feature_dataframe(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert a list of raw records into an ordered DataFrame matching FEATURE_COLUMNS."""
    rows = [build_feature_dict(r) for r in records]
    df = pd.DataFrame(rows)
    return df[FEATURE_COLUMNS]


def map_probability_to_level(
    probability: float,
    threshold_medium: float = 0.40,
    threshold_high: float = 0.70,
) -> str:
    """Map flood probability [0, 1] to Low / Medium / High risk level."""
    if probability >= threshold_high:
        return "High"
    if probability >= threshold_medium:
        return "Medium"
    return "Low"
