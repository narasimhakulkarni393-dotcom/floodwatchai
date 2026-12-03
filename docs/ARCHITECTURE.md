# FloodWatch Karnataka — Architecture & File Tree

## Architecture Overview
1. **Frontend (Vanilla HTML/CSS/JS + Leaflet + Chart.js)**:
   - Served as static/templated pages with `en` and `kn` (ಕನ್ನಡ) i18n JSON files.
   - Classic, sober government/newsroom design (`#F7F5F0` off-white, `#1F2328` charcoal, `#1F4D3A` forest green, `#E6E1D6` stone; no gradients, no purple/blue).
   - Leaflet map restricted to Karnataka bounds (`maxBounds`) with 31 district polygons coloured by current risk.
   - Firebase Authentication (Google Sign-In + Email/Password) on custom login/register page.
   - SEO: unique `<title>`, `<meta name="description">`, `<link rel="canonical">`, `hreflang` (`en`/`kn`), JSON-LD, `/sitemap.xml`, `/robots.txt`, and dedicated `404.html` / `500.html` pages.

2. **Backend (FastAPI + SQLAlchemy + Alembic + MySQL 8)**:
   - Verifies Firebase ID tokens via `firebase-admin`.
   - Validates all user locations against Karnataka GeoJSON (bounding box + point-in-polygon).
   - Exposes `/api/v1/*` endpoints for districts, risk snapshots, user profile/locations/preferences, alerts, unsubscribe, and ML prediction.

3. **ML Pipeline (`model/`)**:
   - Shared feature builder (`model/features.py`) used by both training and inference (zero train/serve skew).
   - Random Forest + XGBoost/LightGBM comparison + optional Keras LSTM (`ENABLE_LSTM`).
   - Time-aware split, class-imbalance handling, prioritising Recall on `High` risk.
   - Saved with `joblib` (`model/artifacts/flood_model.joblib`) + `model/model_card.md` + `docs/MODEL.md`.

4. **Scheduler & Alert Engine (`scheduler/`)**:
   - APScheduler runs every 15 minutes: collects Open-Meteo data for all 31 districts (15-min cache), computes features, runs ML inference, stores `risk_snapshots`.
   - Alert engine evaluates `min_level`, hysteresis (raise at 0.70, clear at 0.60), per-user cooldown (default 6 h), deduplication, and sends bilingual HTML+text emails via SendGrid/SES/Gmail SMTP with exponential backoff.

## File Tree
```text
flood-karnataka/
├── .env.example
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
├── README.md
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/0001_initial.py
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── auth.py
│   ├── geo_utils.py
│   ├── weather.py
│   ├── seed.py
│   └── routers/
│       ├── __init__.py
│       ├── health.py
│       ├── districts.py
│       ├── risk.py
│       ├── auth_routes.py
│       ├── users.py
│       ├── alerts.py
│       ├── predict.py
│       └── seo.py
├── scheduler/
│   ├── __init__.py
│   ├── jobs.py
│   ├── alert_engine.py
│   └── email_provider.py
├── model/
│   ├── __init__.py
│   ├── features.py
│   ├── train.py
│   ├── predict.py
│   ├── lstm_forecast.py
│   ├── model_card.md
│   └── artifacts/
├── geo/
│   └── karnataka_districts.geojson
├── data/
│   └── karnataka_districts.json
├── frontend/
│   ├── index.html
│   ├── login.html
│   ├── dashboard.html
│   ├── settings.html
│   ├── district.html
│   ├── about.html
│   ├── privacy.html
│   ├── 404.html
│   ├── 500.html
│   ├── css/styles.css
│   ├── js/
│   │   ├── app.js
│   │   ├── i18n.js
│   │   ├── map.js
│   │   ├── auth.js
│   │   ├── dashboard.js
│   │   └── scroll.js
│   └── i18n/
│       ├── en.json
│       └── kn.json
├── scripts/
│   └── simulate_flood.py
├── docs/
│   ├── MODEL.md
│   └── SEO_SUBMIT.md
└── tests/
    ├── test_features.py
    ├── test_geo.py
    ├── test_alerts.py
    ├── test_auth_and_i18n.py
    └── test_integration.py
```
