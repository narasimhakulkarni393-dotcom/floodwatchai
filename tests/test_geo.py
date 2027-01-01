"""Tests for Karnataka-only geospatial validation."""

from backend.geo_utils import find_karnataka_district, is_in_karnataka_bbox, load_karnataka_geojson


def test_karnataka_locations_accepted():
    assert is_in_karnataka_bbox(12.9716, 77.5946) is True
    assert find_karnataka_district(12.9716, 77.5946) == "bengaluru-urban"
    assert find_karnataka_district(12.4244, 75.7382) == "kodagu"


def test_outside_karnataka_rejected():
    # Mumbai, Delhi, Chennai
    assert find_karnataka_district(19.0760, 72.8777) is None
    assert find_karnataka_district(28.6139, 77.2090) is None
    assert find_karnataka_district(13.0827, 80.2707) is None


def test_every_district_town_is_inside_its_own_boundary():
    features = load_karnataka_geojson()["features"]
    assert len(features) == 31
    for p in (f["properties"] for f in features):
        assert find_karnataka_district(p["lat"], p["lon"]) == p["slug"]


def test_towns_just_across_the_border_rejected():
    assert find_karnataka_district(12.7409, 77.8253) is None  # Hosur, Tamil Nadu
    assert find_karnataka_district(15.2993, 74.1240) is None  # Goa
