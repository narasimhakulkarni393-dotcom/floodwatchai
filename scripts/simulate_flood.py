"""Demo script: inject simulated heavy rainfall for a Karnataka district and dispatch alerts."""

from __future__ import annotations

import json
import sys

from backend.config import get_settings
from backend.database import Base, SessionLocal, engine
from backend.models import District, RiskSnapshot
from backend.seed import seed_districts
from model.predict import predict
from scheduler.alert_engine import dispatch_alerts_for_district


def simulate_flood(district_slug: str) -> int:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_districts(db)
        district = db.query(District).filter(District.slug == district_slug).first()
        if not district:
            print(f"Error: '{district_slug}' is not a valid Karnataka district slug.")
            return 1

        fake_heavy_rain = {
            "zone": district.zone,
            "elevation_m": district.elevation_m,
            "month": 7,
            "rainfall_now_mm": 45.0,
            "rainfall_24h_mm": 210.0,
            "rainfall_48h_mm": 340.0,
            "rainfall_72h_mm": 450.0,
            "rainfall_7d_mm": 680.0,
            "rainfall_intensity_max_mmh": 55.0,
            "soil_moisture": 0.54,
            "temperature_c": 22.0,
            "humidity_pct": 96.0,
            "upstream_reservoir_signal": 0.85,
        }
        settings = get_settings()
        prob, level = predict(
            fake_heavy_rain,
            model_path=settings.model_path,
            threshold_medium=settings.threshold_medium,
            threshold_high=settings.threshold_high,
        )
        snap = RiskSnapshot(
            district_id=district.id,
            probability=prob,
            level=level,
            features_json=json.dumps(fake_heavy_rain),
        )
        db.add(snap)
        db.commit()

        sent = dispatch_alerts_for_district(db, district, level, prob)
        print(
            f"Simulated heavy rain in {district.name_en} ({district.slug}): "
            f"probability={prob}, level={level}, alerts_sent={sent}"
        )
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/simulate_flood.py <district_slug>")
        sys.exit(1)
    sys.exit(simulate_flood(sys.argv[1]))
