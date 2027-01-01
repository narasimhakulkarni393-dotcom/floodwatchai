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

# Only conditions that cause floods. Temperature, humidity and month are left out on purpose:
# they let the model read a cool, dry winter day as a storm.
NUMERIC_FEATURES = [
    "rainfall_now_mm",
    "rainfall_24h_mm",
    "rainfall_48h_mm",
    "rainfall_72h_mm",
    "rainfall_7d_mm",
    "rainfall_intensity_max_mmh",
    "soil_moisture",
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
}


def build_feature_dict(raw: dict[str, Any]) -> dict[str, float]:
    """Validate, impute, and transform a raw weather+district dict into model features."""
    features: dict[str, float] = {}
    for col in NUMERIC_FEATURES:
        val = raw.get(col)
        if val is None or (isinstance(val, float) and np.isnan(val)):
            val = DEFAULT_IMPUTE_VALUES[col]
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
