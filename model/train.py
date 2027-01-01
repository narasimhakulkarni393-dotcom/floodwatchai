"""Train and evaluate FloodWatch Karnataka ML models (Random Forest + Gradient Boosting)."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import TimeSeriesSplit, cross_val_score

from model.features import FEATURE_COLUMNS, NUMERIC_FEATURES, build_feature_dataframe

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
DISTRICTS_PATH = Path(__file__).resolve().parents[1] / "data" / "karnataka_districts.json"


def generate_karnataka_training_data(n_years: int = 3, seed: int = 42) -> pd.DataFrame:
    """Simulate daily district weather over whole years and label it with rainfall rules.

    The labels are simulated, not recorded floods. The rule is set so that, on wet ground, risk
    turns Medium near IMD "heavy" rain (64.5 mm/day) and High by "very heavy" rain (115.6 mm/day).
    """
    rng = np.random.default_rng(seed)
    districts = json.loads(DISTRICTS_PATH.read_text(encoding="utf-8"))
    dates = pd.date_range("2022-01-01", periods=365 * n_years, freq="D")
    months = dates.month.to_numpy()
    n = len(dates)
    sw = np.isin(months, (6, 7, 8, 9))
    ne = np.isin(months, (10, 11))

    frames = []
    for d in districts:
        zone = d["zone"]
        # chance of a wet day, and typical rain on one
        p_wet, scale = np.full(n, 0.07), np.full(n, 8.0)
        if zone in ("coastal", "malnad"):
            p_wet[sw], scale[sw] = 0.90, 45.0
        else:
            p_wet[sw], scale[sw] = 0.50, 18.0
        p_wet[ne], scale[ne] = 0.40, 20.0
        rain = rng.gamma(0.8, scale) * (rng.random(n) < p_wet)
        rain *= np.where(rng.random(n) < 0.03, 5.0, 1.0)  # rare cloudbursts, in every zone

        daily = pd.Series(rain)
        rain_72h = daily.rolling(3, min_periods=1).sum().to_numpy()
        rain_7d = daily.rolling(7, min_periods=1).sum().to_numpy()
        intensity = rain * rng.uniform(0.12, 0.45, n)
        soil = 0.14 + 0.30 * (1 - np.exp(-rain_7d / 60)) + rng.normal(0, 0.03, n)
        soil = np.clip(soil, 0.05, 0.60)

        zone_bonus = {"coastal": 0.35, "malnad": 0.35, "urban_flooding": 0.15}.get(zone, 0.0)
        score = (
            0.012 * rain
            + 0.005 * rain_72h
            + 0.025 * intensity
            + 1.8 * np.maximum(0.0, soil - 0.35)
            + zone_bonus
        )
        true_prob = 1.0 / (1.0 + np.exp(-2.0 * (score - 2.3)))
        frames.append(
            pd.DataFrame(
                {
                    "day_idx": np.arange(n),
                    "district_slug": d["slug"],
                    "zone": zone,
                    "month": months,
                    "rainfall_now_mm": intensity * rng.random(n),
                    "rainfall_24h_mm": rain,
                    "rainfall_48h_mm": daily.rolling(2, min_periods=1).sum().to_numpy(),
                    "rainfall_72h_mm": rain_72h,
                    "rainfall_7d_mm": rain_7d,
                    "rainfall_intensity_max_mmh": intensity,
                    "soil_moisture": soil,
                    "true_prob": true_prob,
                    "flood_event": (rng.random(n) < true_prob).astype(int),
                }
            )
        )
    return pd.concat(frames).sort_values("day_idx", kind="stable").reset_index(drop=True)


def split_index(df: pd.DataFrame) -> int:
    """First row of the last year: train on earlier years, test on one whole unseen year."""
    return int((df["day_idx"] < df["day_idx"].max() + 1 - 365).sum())


def train_and_evaluate() -> dict:
    """Train both models, pick one by cross-validation on the training years, save it."""
    df = generate_karnataka_training_data()
    X = build_feature_dataframe(df.to_dict(orient="records"))
    y = df["flood_event"].to_numpy()
    split_idx = split_index(df)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]

    # More rain or wetter soil must never lower the predicted risk.
    never_lower = [1 if c in NUMERIC_FEATURES else 0 for c in FEATURE_COLUMNS]
    candidates = {
        "random_forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            min_samples_leaf=20,
            monotonic_cst=never_lower,
            random_state=42,
            n_jobs=-1,
        ),
        "gradient_boosting": HistGradientBoostingClassifier(
            max_iter=150,
            max_depth=4,
            learning_rate=0.06,
            min_samples_leaf=40,
            monotonic_cst=never_lower,
            random_state=42,
        ),
    }

    results = {}
    for name, clf in candidates.items():
        # Log loss scores the probabilities themselves, which decide Low / Medium / High.
        cv = cross_val_score(
            clf, X_train, y_train, cv=TimeSeriesSplit(n_splits=3), scoring="neg_log_loss"
        )
        clf.fit(X_train, y_train)
        y_pred = clf.predict(X_test)
        results[name] = {
            "cv_log_loss": round(float(-cv.mean()), 4),
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
            "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, clf.predict_proba(X_test)[:, 1])), 4),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        }
    best_name = min(results, key=lambda k: results[k]["cv_log_loss"])

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    artifact_path = ARTIFACTS_DIR / "flood_model.joblib"
    joblib.dump(
        {
            "model": candidates[best_name],
            "model_name": best_name,
            "feature_columns": FEATURE_COLUMNS,
            "metrics": results,
        },
        artifact_path,
    )
    print(f"Saved {best_name} to {artifact_path}")
    print(json.dumps(results, indent=2))
    return results


if __name__ == "__main__":
    train_and_evaluate()
