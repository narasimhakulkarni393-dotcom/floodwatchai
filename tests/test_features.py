"""Tests for shared ML feature builder and threshold mapping."""

from model.features import FEATURE_COLUMNS, build_feature_dataframe, map_probability_to_level


def test_feature_dataframe_columns_and_imputation():
    df = build_feature_dataframe([{"zone": "malnad", "month": 7, "rainfall_24h_mm": 120.0}])
    assert list(df.columns) == FEATURE_COLUMNS
    assert df.loc[0, "rainfall_24h_mm"] == 120.0
    assert df.loc[0, "soil_moisture"] == 0.25  # missing value filled in
    assert df.loc[0, "zone_malnad"] == 1.0
    assert df.loc[0, "zone_coastal"] == 0.0


def test_threshold_mapping():
    assert map_probability_to_level(0.20) == "Low"
    assert map_probability_to_level(0.40) == "Medium"
    assert map_probability_to_level(0.69) == "Medium"
    assert map_probability_to_level(0.70) == "High"
