# Model Card — FloodWatch Karnataka

## Model Details
- **Model Name**: FloodWatch Karnataka District Flood Risk Classifier
- **Algorithms**: Random Forest (`class_weight="balanced"`) & Gradient Boosting comparison; best model selected by **Recall** on the flood-event class.
- **Granularity**: District-level (31 districts of Karnataka, India).
- **Inputs**: `rainfall_now_mm`, `rainfall_24h_mm`, `rainfall_48h_mm`, `rainfall_72h_mm`, `rainfall_7d_mm`, `rainfall_intensity_max_mmh`, `soil_moisture`, `temperature_c`, `humidity_pct`, `month`, `is_sw_monsoon`, `is_ne_monsoon`, `elevation_m`, `upstream_reservoir_signal`, and one-hot `zone`.
- **Outputs**: Flood probability `[0.0, 1.0]` mapped to `Low` (`<0.40`), `Medium` (`0.40–0.69`), `High` (`>=0.70`).

## Intended Use
- Early-warning situational awareness for residents of Karnataka.
- **Not** an official government warning; always cross-check KSNDMC, KSDMA, IMD Bengaluru, and CWC.

## Limitations
1. **Sparse historical flood labels**: District-level flood event inventories are incomplete and uneven across taluks.
2. **No live river-gauge or reservoir-outflow telemetry**: Open-Meteo provides meteorological/soil variables only; dam releases (Almatti, Narayanpur, KRS, Kabini, Tungabhadra) are not directly ingested.
3. **Coarse spatial resolution**: One representative coordinate per district HQ cannot capture localized urban waterlogging (e.g. Bengaluru) or micro-catchment landslides (e.g. Kodagu).
