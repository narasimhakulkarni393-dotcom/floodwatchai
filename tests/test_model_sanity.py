"""The saved model must behave sensibly: no rain means Low, extreme rain means High."""

import pytest

from model.features import FLOOD_ZONES
from model.predict import predict


def weather(zone, mm_per_day, soil, temperature=17.0):
    return {
        "zone": zone,
        "rainfall_now_mm": mm_per_day * 0.1,
        "rainfall_24h_mm": mm_per_day,
        "rainfall_48h_mm": mm_per_day * 1.4,
        "rainfall_72h_mm": mm_per_day * 1.6,
        "rainfall_7d_mm": mm_per_day * 2.0,
        "rainfall_intensity_max_mmh": mm_per_day * 0.25,
        "soil_moisture": soil,
        "temperature_c": temperature,
        "humidity_pct": 90.0,
        "month": 1,
    }


@pytest.mark.parametrize("zone", FLOOD_ZONES)
def test_no_or_light_rain_is_low(zone):
    for mm in (0, 2, 10, 15):
        for soil in (0.10, 0.25, 0.45):
            assert predict(weather(zone, mm, soil))[1] == "Low", (mm, soil)


@pytest.mark.parametrize("zone", FLOOD_ZONES)
def test_very_heavy_rain_warns(zone):
    assert predict(weather(zone, 116, 0.42))[1] in ("Medium", "High")
    assert predict(weather(zone, 205, 0.45))[1] == "High"


@pytest.mark.parametrize("zone", FLOOD_ZONES)
def test_more_rain_never_lowers_risk(zone):
    probs = [predict(weather(zone, mm, 0.40))[0] for mm in range(0, 420, 20)]
    assert probs == sorted(probs)


def test_temperature_does_not_change_risk():
    assert predict(weather("malnad", 0, 0.2, 12.0)) == predict(weather("malnad", 0, 0.2, 35.0))
