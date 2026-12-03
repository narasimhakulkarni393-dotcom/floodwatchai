"""Open-Meteo weather collector with 15-minute in-memory caching."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from backend.config import get_settings

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
IST = timezone(timedelta(hours=5, minutes=30))  # matches the "timezone" param below

# Cache: district_slug -> (timestamp, raw_feature_dict, hourly_forecast_list)
_WEATHER_CACHE: dict[str, tuple[float, dict[str, Any], list[float]]] = {}


async def fetch_district_weather(
    slug: str,
    lat: float,
    lon: float,
    zone: str,
    elevation_m: float,
    force_refresh: bool = False,
) -> tuple[dict[str, Any], list[float]]:
    """Fetch live + 48h forecast weather from Open-Meteo for one Karnataka district HQ."""
    settings = get_settings()
    now = time.time()
    cached = _WEATHER_CACHE.get(slug)
    if cached and not force_refresh and (now - cached[0]) < settings.open_meteo_cache_seconds:
        return cached[1], cached[2]

    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "precipitation,relative_humidity_2m,temperature_2m,soil_moisture_0_to_7cm",
        "past_days": 7,
        "forecast_days": 2,
        "timezone": "Asia/Kolkata",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(OPEN_METEO_FORECAST_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    hourly = data.get("hourly", {})
    precip = [float(x or 0.0) for x in hourly.get("precipitation", [])]
    temp = [float(x if x is not None else 26.0) for x in hourly.get("temperature_2m", [])]
    hum = [float(x if x is not None else 70.0) for x in hourly.get("relative_humidity_2m", [])]
    soil = [float(x if x is not None else 0.25) for x in hourly.get("soil_moisture_0_to_7cm", [])]

    # Locate the current IST hour in the series (hourly[0] is 00:00 seven days ago, so
    # a fixed index like 167 would be yesterday 23:00 and drop today's rain).
    now_ist = datetime.now(IST)
    times = hourly.get("time", [])
    current_hour = now_ist.strftime("%Y-%m-%dT%H:00")
    now_idx = times.index(current_hour) if current_hour in times else min(167, max(0, len(precip) - 49))
    past_precip = precip[: now_idx + 1]
    forecast_precip = precip[now_idx + 1 : now_idx + 49]

    raw_features = {
        "zone": zone,
        "elevation_m": elevation_m,
        "month": now_ist.month,
        "rainfall_now_mm": past_precip[-1] if past_precip else 0.0,
        "rainfall_24h_mm": sum(past_precip[-24:]) if past_precip else 0.0,
        "rainfall_48h_mm": sum(past_precip[-48:]) if past_precip else 0.0,
        "rainfall_72h_mm": sum(past_precip[-72:]) if past_precip else 0.0,
        "rainfall_7d_mm": sum(past_precip[-168:]) if past_precip else 0.0,
        "rainfall_intensity_max_mmh": max(past_precip[-24:], default=0.0),
        "soil_moisture": soil[now_idx] if soil else 0.25,
        "temperature_c": temp[now_idx] if temp else 26.0,
        "humidity_pct": hum[now_idx] if hum else 70.0,
        "upstream_reservoir_signal": 0.0,
    }

    _WEATHER_CACHE[slug] = (now, raw_features, forecast_precip)
    return raw_features, forecast_precip
