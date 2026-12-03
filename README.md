# FloodWatch Karnataka — AI-Based Real-Time Flood Detection & Early Warning System

A production-ready web application exclusively for **Karnataka State, India** (all 31 districts), combining Open-Meteo live weather data, zone-aware ML flood risk prediction, Firebase Authentication, and bilingual (English / ಕನ್ನಡ) email alerts.

## Quick Start (Local)
1. Copy `.env.example` to `.env` and fill in your credentials.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Train the baseline ML model:
   ```bash
   python -m model.train
   ```
4. Run the API & frontend:
   ```bash
   uvicorn backend.main:app --reload --port 8000
   ```
5. Run tests:
   ```bash
   pytest -v
   ```
6. Demo heavy-rain simulation:
   ```bash
   python scripts/simulate_flood.py kodagu
   ```

## Docker Compose (MySQL 8 + API + 15-min Scheduler)
```bash
docker compose up --build
```

## Firebase Setup
1. Create a Firebase project and enable **Authentication → Sign-in method → Email/Password** and **Google**.
2. Add your domain (`localhost`, `127.0.0.1`, and production domain) under **Authentication → Settings → Authorized domains**.
3. Download the Firebase Admin SDK service account JSON and set `FIREBASE_CREDENTIALS_PATH` in `.env`.

## Email DNS Setup (SPF / DKIM / DMARC)
- **SPF**: Add `v=spf1 include:sendgrid.net ~all` (or Amazon SES `include:amazonses.com`) to your domain TXT records.
- **DKIM**: Enable domain authentication in SendGrid/SES and add the provided CNAME/TXT records.
- **DMARC**: Add `_dmarc` TXT record: `v=DMARC1; p=quarantine; rua=mailto:dmarc@your-domain`.

## Note on Emergency Helplines
Configured in `.env` (`HELPLINE_NATIONAL=112`, `HELPLINE_STATE_DISASTER=1070`, `HELPLINE_DISTRICT_CONTROL=1077`, `HELPLINE_NDRF=011-24363260`). **Please verify these numbers** against official KSNDMC / KSDMA circulars before production deployment.
