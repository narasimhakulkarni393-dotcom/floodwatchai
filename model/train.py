"""Train and evaluate FloodWatch Karnataka ML models (Random Forest + Gradient Boosting/XGBoost)."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from model.features import FEATURE_COLUMNS, build_feature_dataframe

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
DISTRICTS_PATH = Path(__file__).resolve().parents[1] / "data" / "karnataka_districts.json"


def generate_karnataka_training_data(n_days_per_district: int = 180, seed: int = 42) -> pd.DataFrame:
    """Build a time-ordered Karnataka district dataset aligned with Open-Meteo features.

    In production, replace or augment with joined Kaggle India/Karnataka flood event labels
    and Open-Meteo Archive API daily/hourly pulls.
    """
    rng = np.random.default_rng(seed)
    with open(DISTRICTS_PATH, encoding="utf-8") as f:
        districts = json.load(f)

    records = []
    for day_idx in range(n_days_per_district):
        month = ((day_idx // 30) % 12) + 1
        is_sw = month in (6, 7, 8, 9)
        is_ne = month in (10, 11)
        for d in districts:
            zone = d["zone"]
            base_rain = 2.0
            if is_sw and zone in ("coastal", "malnad"):
                base_rain = 42.0
            elif is_sw and zone == "north_river_basin":
                base_rain = 18.0
            elif is_ne and zone in ("urban_flooding", "south_interior"):
                base_rain = 22.0
            elif is_sw:
                base_rain = 14.0

            rain_24h = float(max(0.0, rng.gamma(shape=1.5, scale=base_rain)))
            rain_now = float(max(0.0, rain_24h * rng.uniform(0.02, 0.25)))
            rain_48h = float(rain_24h * rng.uniform(1.2, 2.1))
            rain_72h = float(rain_48h * rng.uniform(1.1, 1.6))
            rain_7d = float(rain_72h * rng.uniform(1.3, 2.2))
            intensity = float(max(rain_now, rain_24h * rng.uniform(0.12, 0.45)))
            soil = float(np.clip(0.18 + 0.003 * rain_72h + rng.normal(0, 0.04), 0.05, 0.60))
            temp = float(np.clip(28.0 - 0.05 * rain_24h + rng.normal(0, 2.0), 16.0, 40.0))
            humidity = float(np.clip(55.0 + 0.4 * rain_24h + rng.normal(0, 6.0), 30.0, 100.0))
            upstream = float(np.clip((rain_72h / 180.0) if zone == "north_river_basin" else 0.0, 0.0, 1.0))

            # Flood risk score grounded in Karnataka monsoon thresholds
            risk_score = (
                0.012 * rain_24h
                + 0.005 * rain_72h
                + 0.025 * intensity
                + 1.8 * max(0.0, soil - 0.35)
                + (0.35 if zone in ("coastal", "malnad") else 0.15 if zone == "urban_flooding" else 0.0)
                + 0.4 * upstream
            )
            prob_true = 1.0 / (1.0 + np.exp(-(risk_score - 2.3)))
            label = int(rng.random() < prob_true)

            records.append(
                {
                    "day_idx": day_idx,
                    "district_slug": d["slug"],
                    "zone": zone,
                    "rainfall_now_mm": rain_now,
                    "rainfall_24h_mm": rain_24h,
                    "rainfall_48h_mm": rain_48h,
                    "rainfall_72h_mm": rain_72h,
                    "rainfall_7d_mm": rain_7d,
                    "rainfall_intensity_max_mmh": intensity,
                    "soil_moisture": soil,
                    "temperature_c": temp,
                    "humidity_pct": humidity,
                    "month": month,
                    "elevation_m": d["elevation_m"],
                    "upstream_reservoir_signal": upstream,
                    "flood_event": label,
                }
            )
    df = pd.DataFrame(records).sort_values("day_idx").reset_index(drop=True)
    return df


def train_and_evaluate() -> dict:
    """Train Random Forest and Gradient Boosting with time-aware split, save best artifact."""
    df = generate_karnataka_training_data()
    X = build_feature_dataframe(df.to_dict(orient="records"))
    y = df["flood_event"].values

    # Time-aware 80/20 split (no future leakage)
    split_idx = int(len(df) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]

    rf_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=200,
                    max_depth=10,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    gb_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "clf",
                GradientBoostingClassifier(
                    n_estimators=150,
                    max_depth=4,
                    learning_rate=0.08,
                    random_state=42,
                ),
            ),
        ]
    )

    tscv = TimeSeriesSplit(n_splits=3)
    results = {}
    best_model = None
    best_recall = -1.0
    best_name = ""

    for name, pipe in [("random_forest", rf_pipe), ("gradient_boosting", gb_pipe)]:
        cv_recalls = []
        for tr_idx, val_idx in tscv.split(X_train):
            pipe.fit(X_train.iloc[tr_idx], y_train[tr_idx])
            preds = pipe.predict(X_train.iloc[val_idx])
            cv_recalls.append(recall_score(y_train[val_idx], preds, zero_division=0))

        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        y_prob = pipe.predict_proba(X_test)[:, 1]

        rec = recall_score(y_test, y_pred, zero_division=0)
        metrics = {
            "cv_recall_mean": round(float(np.mean(cv_recalls)), 4),
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "recall": round(float(rec), 4),
            "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        }
        results[name] = metrics
        # Prioritise RECALL on the positive/High flood class
        if rec > best_recall:
            best_recall = rec
            best_model = pipe
            best_name = name

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    artifact_path = ARTIFACTS_DIR / "flood_model.joblib"
    joblib.dump(
        {
            "model": best_model,
            "model_name": best_name,
            "feature_columns": FEATURE_COLUMNS,
            "metrics": results,
        },
        artifact_path,
    )
    print(f"Saved best model ({best_name}, recall={best_recall:.4f}) to {artifact_path}")
    print(classification_report(y_test, best_model.predict(X_test), zero_division=0))
    return results


if __name__ == "__main__":
    train_and_evaluate()
