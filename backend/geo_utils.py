"""Karnataka-only geospatial validation (bounding box + GeoJSON point-in-polygon)."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

from shapely.geometry import Point, shape

KARNATAKA_BBOX = {
    "min_lat": 11.5,
    "max_lat": 18.5,
    "min_lon": 74.0,
    "max_lon": 78.6,
}

GEOJSON_PATH = Path(__file__).resolve().parents[1] / "geo" / "karnataka_districts.geojson"
DISTRICTS_JSON_PATH = Path(__file__).resolve().parents[1] / "data" / "karnataka_districts.json"


@lru_cache(maxsize=1)
def load_karnataka_geojson() -> dict[str, Any]:
    with open(GEOJSON_PATH, encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _district_polygons() -> list[tuple[str, Any]]:
    geojson = load_karnataka_geojson()
    return [
        (feat["properties"]["slug"], shape(feat["geometry"]))
        for feat in geojson.get("features", [])
    ]


@lru_cache(maxsize=1)
def _district_centers() -> list[dict[str, Any]]:
    with open(DISTRICTS_JSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def is_in_karnataka_bbox(lat: float, lon: float) -> bool:
    """Fast bounding-box pre-check for Karnataka."""
    return (
        KARNATAKA_BBOX["min_lat"] <= lat <= KARNATAKA_BBOX["max_lat"]
        and KARNATAKA_BBOX["min_lon"] <= lon <= KARNATAKA_BBOX["max_lon"]
    )


def find_karnataka_district(lat: float, lon: float) -> str | None:
    """Return district slug if (lat, lon) is inside Karnataka, else None."""
    if not is_in_karnataka_bbox(lat, lon):
        return None

    pt = Point(lon, lat)
    for slug, poly in _district_polygons():
        if poly.contains(pt) or poly.touches(pt):
            return slug

    # Fallback: if inside Karnataka bbox but between simplified polygon borders,
    # check if within 45 km of any Karnataka district HQ.
    nearest_slug = None
    nearest_dist = float("inf")
    for d in _district_centers():
        dist = _haversine_km(lat, lon, d["lat"], d["lon"])
        if dist < nearest_dist:
            nearest_dist = dist
            nearest_slug = d["slug"]

    if nearest_dist <= 45.0:
        return nearest_slug
    return None


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))
