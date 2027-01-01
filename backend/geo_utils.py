"""Karnataka-only geospatial validation (bounding box + GeoJSON point-in-polygon)."""

from __future__ import annotations

import json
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

    # Borders are simplified to about 400 m, so accept points up to about 1 km outside one.
    slug, poly = min(_district_polygons(), key=lambda item: item[1].distance(pt))
    return slug if poly.distance(pt) <= 0.01 else None
