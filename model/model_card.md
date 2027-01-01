# Model Card — FloodWatch Karnataka

## Model Details
- **Model Name**: FloodWatch Karnataka District Flood Risk Classifier
- **Algorithm**: Gradient boosting, chosen over a random forest by cross-validated log loss.
- **Granularity**: District-level (31 districts of Karnataka, India).
- **Inputs**: rainfall (now, 24 h, 48 h, 72 h, 7 days), peak hourly rainfall, soil moisture and flood zone.
- **Outputs**: Flood probability `[0.0, 1.0]` mapped to `Low` (`<0.40`), `Medium` (`0.40–0.69`), `High` (`>=0.70`).

## Intended Use
- Early-warning situational awareness for residents of Karnataka.
- **Not** an official government warning; always cross-check KSNDMC, KSDMA, IMD Bengaluru, and CWC.

## Limitations
1. **Simulated training labels**: labels come from a rainfall rule, not recorded floods. See `docs/MODEL.md`.
2. **No live river-gauge or reservoir-outflow telemetry**: Open-Meteo provides meteorological/soil variables only; dam releases (Almatti, Narayanpur, KRS, Kabini, Tungabhadra) are not directly ingested.
3. **Coarse spatial resolution**: One representative coordinate per district HQ cannot capture localized urban waterlogging (e.g. Bengaluru) or micro-catchment landslides (e.g. Kodagu).
