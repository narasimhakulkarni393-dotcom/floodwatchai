"""Inference wrapper for FloodWatch Karnataka."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib

from model.features import build_feature_dataframe, map_probability_to_level

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "artifacts" / "flood_model.joblib"


@lru_cache(maxsize=1)
def load_model_bundle(model_path: str | None = None) -> dict[str, Any]:
    """Load the persisted joblib model bundle."""
    path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Model artifact not found at {path}. Run `python -m model.train` first."
        )
    return joblib.load(path)


def predict(
    raw_features: dict[str, Any],
    model_path: str | None = None,
    threshold_medium: float = 0.40,
    threshold_high: float = 0.70,
) -> tuple[float, str]:
    """Return (probability, risk_level) for a single district weather/feature dict."""
    bundle = load_model_bundle(model_path)
    clf = bundle["model"]
    X = build_feature_dataframe([raw_features])
    prob = float(clf.predict_proba(X)[0][1])
    level = map_probability_to_level(
        prob,
        threshold_medium=threshold_medium,
        threshold_high=threshold_high,
    )
    return round(prob, 4), level
