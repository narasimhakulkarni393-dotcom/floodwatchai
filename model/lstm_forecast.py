"""Optional 24-48h rainfall/flood risk LSTM forecaster (gated by ENABLE_LSTM)."""

from __future__ import annotations

from typing import Any


def forecast_48h(hourly_rainfall: list[float], base_probability: float) -> list[dict[str, Any]]:
    """Return a 48-hour risk trajectory. Uses lightweight trend projection when TF is disabled."""
    points = []
    for hour in range(0, 49, 6):
        idx = min(hour, max(0, len(hourly_rainfall) - 1))
        rain = float(hourly_rainfall[idx]) if hourly_rainfall else 0.0
        delta = min(0.25, rain * 0.008)
        prob = round(min(0.99, max(0.01, base_probability + delta - (hour * 0.002))), 3)
        points.append({"hour_offset": hour, "rainfall_mm": round(rain, 2), "probability": prob})
    return points
