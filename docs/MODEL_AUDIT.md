# Model Audit — Stage 0 (2026-12-03)

> Describes the first model. It was replaced on 1 January 2027; see `docs/MODEL.md`.

All numbers come from `docs/results/stage0.json`, produced by `python -m model.audit_stage0`.
Model audited: `model/artifacts/flood_model.joblib` (selected model: `gradient_boosting`).

## Verdict

**The current model can't be used as a flood early-warning model, and none of its metrics should go on the website.**
It was trained and tested on **synthetic data**. The function `generate_karnataka_training_data()` invents
the rainfall values and then makes up each label by sampling from a hand-written formula of those same features
(`risk_score -> sigmoid(score - 2.3) -> coin flip`). No real flood record is used anywhere. So the metrics only
show how well the model rebuilds that formula. They say nothing about how well it predicts floods in Karnataka.

## 1. Reproduced metrics (time-ordered 80/20 split, threshold 0.5)

| Model (test set, n=1,116, 248 positives) | Precision | Recall | F1 | PR-AUC | ROC-AUC | Brier |
|---|---|---|---|---|---|---|
| **Current model (GBM)** | 0.493 | 0.423 | 0.455 | 0.494 | 0.714 | 0.171 |
| Baseline: 72h rain >= train p95 | 0.297 | 0.883 | 0.445 | 0.290 | 0.617 | 0.523 |
| Baseline: climatology (district x month) | 0.000 | 0.000 | 0.000 | 0.245 | 0.497 | 0.201 |
| Baseline: logistic regression | 0.255 | 0.947 | 0.402 | **0.535** | **0.730** | 0.391 |
| Ceiling: true generator probability | 0.788 | 0.434 | 0.560 | 0.633 | 0.767 | 0.133 |

Confusion matrix (current model): TN 755, FP 108, FN 143, TP 105.

**The current model doesn't beat logistic regression on ranking (PR-AUC 0.494 vs 0.535, ROC-AUC 0.714 vs 0.730).**
Climatology scores zero because no month in the test set appears in the training set for the same district (problem 2).

### Per zone (current model)

| Zone | n | Positives | Precision | Recall | PR-AUC |
|---|---|---|---|---|---|
| Coastal | 108 | 42 | 0.679 | 0.452 | 0.650 |
| Malnad | 144 | 56 | 0.673 | 0.661 | 0.739 |
| North river basins | 468 | 98 | 0.398 | 0.500 | 0.429 |
| Urban | 72 | 15 | 0.375 | 0.200 | 0.437 |
| South interior | 324 | 54 | 0.308 | **0.074** | 0.242 |

### Per season (current model)

| Season | n | Positives | Recall | PR-AUC |
|---|---|---|---|---|
| Jun–Sep | 930 | 248 | 0.452 | 0.516 |
| Oct–Nov | — | — | **no data** | — |
| Dry | 186 | 17 | **0.000** | 0.089 |

## 2. Leakage and validation checks

| Check | Result |
|---|---|
| Random vs time split | Time-ordered split (OK in principle). |
| Same district in train and test | All 31 districts are in both sets. There is no spatial validation. |
| Features computed with future data | None in the generator. Live serving had a time-alignment bug (problem 9, fixed). |
| Duplicate rows | 0. |
| Label derived from features | **Yes. The label is a direct random function of the features.** This is the core problem. |
| Test set used for model selection | **Yes.** `train.py` picks RF vs GBM by *test* recall (`if rec > best_recall`). |

## 3. Label quality

- Source: synthetic, from the generator's formula. There are no KSNDMC/KSDMA, EM-DAT, DFO or news records.
- Coverage: 180 "days" x 31 districts. The months are made up as 30-day blocks, so the **training set has only Jan–May**,
  the test set has only May–June, and **Oct–Nov never appears**.
- The positive share (12.96%) comes from the formula's offset, not from real flood frequency.
- "No flood" means "the coin flip came up 0". It doesn't mean anyone checked and found no flood.

## 4. Train/serve skew (`backend/weather.py` vs training generator)

| Item | Finding |
|---|---|
| "Now" index | **Bug (fixed).** `now_idx` was hard-coded to 167. Open-Meteo `past_days=7` starts at 00:00 IST seven days ago, so index 167 is *yesterday 23:00*. Today's rain was left out of every rolling window, and elapsed hours were counted as "forecast". It now looks up the current IST hour in `hourly.time`. Checked against the live API (216 hours; index 168 = today 00:00). |
| Month time zone | Used UTC; now uses IST. |
| `upstream_reservoir_signal` | **Skew.** In training it is non-zero for north-basin districts, and it is just `rain_72h/180`, not reservoir data. Live it is always 0, so north-basin risk is pushed down. |
| Missing values | Missing precipitation becomes 0 mm and missing soil/temperature become defaults. A data outage reads as **Low** with no warning. |
| Soil moisture units | Live data is Open-Meteo `soil_moisture_0_to_7cm` (m³/m³). The training range 0.05–0.60 was made up. We can't check alignment without real archive data. |
| Automated skew test | None exists yet. |

## 5. Other findings

- `model/lstm_forecast.py` is **not an LSTM**. It's a linear heuristic (`prob + rain*0.008 - hour*0.002`).
- The Medium/High thresholds (0.40/0.70) aren't based on any cost analysis, and the probabilities aren't calibrated.
- `docs/MODEL.md` and `model_card.md` say the model is trained on a Kaggle flood inventory joined with the Open-Meteo archive.
  **The code doesn't do that.** Both docs need rewriting before they go on the Methodology page.

## 6. Ranked problems

1. **No real labels or real history.** Everything is synthetic, so all metrics are meaningless for real floods.
2. **No monsoon in training and no Oct–Nov at all.**
3. **It doesn't beat logistic regression** on PR-AUC or ROC-AUC.
4. **Live data outages silently become "Low".**
5. **`upstream_reservoir_signal` skew** pushes north-basin risk down when serving live.
6. **The test set was used for model selection**, and there's no spatial or leave-one-year-out validation.
7. **Uncalibrated probabilities and arbitrary thresholds.**
8. **The docs misdescribe the data and the "LSTM".**
9. ~~Live rolling windows dropped today's rain~~ (**fixed** in `backend/weather.py`).

## What Stage 1 needs before it can start

Real, documented flood labels per district and date. The Open-Meteo archive can supply the features,
but labels can't be made up. Options: the Dartmouth Flood Observatory archive (public), EM-DAT (free account),
KSNDMC/KSDMA reports, or a Kaggle India flood inventory (Kaggle credentials).
