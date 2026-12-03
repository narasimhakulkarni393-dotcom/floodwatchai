"""Tests for Karnataka-only geospatial validation."""

from backend.geo_utils import find_karnataka_district, is_in_karnataka_bbox


def test_karnataka_locations_accepted():
    assert is_in_karnataka_bbox(12.9716, 77.5946) is True
    assert find_karnataka_district(12.9716, 77.5946) == "bengaluru-urban"
    assert find_karnataka_district(12.4244, 75.7382) == "kodagu"


def test_outside_karnataka_rejected():
    # Mumbai, Delhi, Chennai
    assert find_karnataka_district(19.0760, 72.8777) is None
    assert find_karnataka_district(28.6139, 77.2090) is None
    assert find_karnataka_district(13.0827, 80.2707) is None
