"""Stage 0 audit: reproduce current model metrics and compare to baselines.

Run: python -m model.audit_stage0   -> writes docs/results/stage0.json
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from model.features import build_feature_dataframe
from model.train import ARTIFACTS_DIR, generate_karnataka_training_data

OUT = Path(__file__).resolve().parents[1] / "docs" / "results" / "stage0.json"


def season(m: int) -> str:
    return "jun_sep" if m in (6, 7, 8, 9) else "oct_nov" if m in (10, 11) else "dry"


def metrics(y, prob, thr=0.5) -> dict:
    pred = (prob >= thr).astype(int)
    out = {"n": int(len(y)), "positives": int(y.sum())}
    out.update(
        accuracy=accuracy_score(y, pred),
        precision=precision_score(y, pred, zero_division=0),
        recall=recall_score(y, pred, zero_division=0),
        f1=f1_score(y, pred, zero_division=0),
        brier=brier_score_loss(y, prob),
        confusion_matrix=confusion_matrix(y, pred, labels=[0, 1]).tolist(),
    )
    if 0 < y.sum() < len(y):
        out.update(pr_auc=average_precision_score(y, prob), roc_auc=roc_auc_score(y, prob))
    return {k: round(float(v), 4) if isinstance(v, float) else v for k, v in out.items()}


def oracle_prob(df) -> np.ndarray:
    """The exact probability the generator used to draw each label (Bayes-optimal ceiling)."""
    z = df["zone"]
    zone_bonus = np.where(z.isin(["coastal", "malnad"]), 0.35, np.where(z == "urban_flooding", 0.15, 0.0))
    score = (
        0.012 * df.rainfall_24h_mm
        + 0.005 * df.rainfall_72h_mm
        + 0.025 * df.rainfall_intensity_max_mmh
        + 1.8 * np.maximum(0.0, df.soil_moisture - 0.35)
        + zone_bonus
        + 0.4 * df.upstream_reservoir_signal
    )
    return (1.0 / (1.0 + np.exp(-(score - 2.3)))).to_numpy()


def main() -> dict:
    df = generate_karnataka_training_data()
    X = build_feature_dataframe(df.to_dict(orient="records"))
    y = df["flood_event"].to_numpy()
    split = int(len(df) * 0.8)
    tr, te = slice(0, split), slice(split, None)
    dte = df.iloc[te]

    bundle = joblib.load(ARTIFACTS_DIR / "flood_model.joblib")
    p_model = bundle["model"].predict_proba(X.iloc[te])[:, 1]

    # Baselines, all fit on the train slice only
    thr72 = np.percentile(df.rainfall_72h_mm.iloc[tr], 95)
    p_rule = (dte.rainfall_72h_mm >= thr72).astype(float).to_numpy()
    clim = df.iloc[tr].groupby(["district_slug", "month"])["flood_event"].mean()
    fallback = y[tr].mean()
    p_clim = np.array([clim.get((d, m), fallback) for d, m in zip(dte.district_slug, dte.month)])
    lr = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000))
    p_lr = lr.fit(X.iloc[tr], y[tr]).predict_proba(X.iloc[te])[:, 1]
    p_oracle = oracle_prob(dte)

    res: dict = {
        "data": {
            "source": "SYNTHETIC: model/train.py::generate_karnataka_training_data (no real observations)",
            "rows": len(df),
            "positive_rate": round(float(y.mean()), 4),
            "months_present_train": sorted(df.iloc[tr].month.unique().tolist()),
            "months_present_test": sorted(dte.month.unique().tolist()),
            "duplicate_feature_rows": int(X.duplicated().sum()),
            "districts_in_both_train_and_test": int(
                len(set(df.iloc[tr].district_slug) & set(dte.district_slug))
            ),
            "saved_model": bundle["model_name"],
        },
        "test_overall": {
            "current_model": metrics(y[te], p_model),
            "baseline_rain72h_p95_rule": metrics(y[te], p_rule),
            "baseline_climatology_district_month": metrics(y[te], p_clim),
            "baseline_logistic_regression": metrics(y[te], p_lr),
            "oracle_true_generator_prob": metrics(y[te], p_oracle),
        },
        "test_by_zone": {
            z: metrics(y[te][m], p_model[m]) for z in sorted(dte.zone.unique()) if (m := (dte.zone == z).to_numpy()).any()
        },
        "test_by_season": {
            s: metrics(y[te][m], p_model[m])
            for s in ("jun_sep", "oct_nov", "dry")
            if (m := (dte.month.map(season) == s).to_numpy()).any()
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=2), encoding="utf-8")
    # served copy for /api/v1/risk/model/info (docs/ is not deployed)
    (Path(__file__).resolve().parent / "artifacts" / "validation.json").write_text(
        json.dumps(res, indent=2), encoding="utf-8"
    )
    return res


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
