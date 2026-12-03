# ML Methodology & Dataset Selection (`docs/MODEL.md`)

## Dataset Selection Rule
Every model input feature **must** be obtainable at real-time inference from the **Open-Meteo Forecast API** (and district metadata).

## Kaggle Dataset Evaluation
When querying Kaggle for India/Karnataka flood datasets (e.g. `kaggle datasets list -s "india flood"` or `"karnataka rainfall"`):
1. **Rejected — Pure river-gauge / dam-level datasets**: Require live CWC/KSNDMC gauge telemetry not available in Open-Meteo.
2. **Rejected — Satellite/SAR imagery flood masks**: Require Sentinel-1/2 processing pipelines and cannot run on 15-minute Open-Meteo tabular cycles.
3. **Selected Primary Pattern — District-level Monsoon Rainfall + Flood Event Inventory**: Joined with **Open-Meteo Historical Archive API** (`era5` / `archive-api.open-meteo.com`) for daily/hourly rainfall, soil moisture, temperature, and humidity at each Karnataka district HQ.

## Training & Evaluation
- **Split**: Time-aware 80/20 split + `TimeSeriesSplit(n_splits=3)` to prevent future leakage.
- **Class Imbalance**: Handled via `class_weight="balanced"`.
- **Metric Priority**: **Recall** on the `High` flood class is prioritised to minimize missed flood warnings, alongside Precision, F1, ROC-AUC, and Confusion Matrix.
