"""APScheduler background job: collect Open-Meteo data, predict risk, dispatch alerts."""

from __future__ import annotations

import asyncio
import json
import logging

from backend.config import get_settings
from backend.database import SessionLocal
from backend.models import District, RiskSnapshot
from backend.weather import fetch_district_weather
from model.predict import predict
from scheduler.alert_engine import LEVEL_RANK, dispatch_digest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("floodwatch.scheduler")


async def run_collection_cycle() -> None:
    """Fetch weather for all 31 Karnataka districts, predict risk, and dispatch alerts."""
    settings = get_settings()
    db = SessionLocal()
    try:
        districts = db.query(District).all()
        alerts = []
        for d in districts:
            try:
                raw_features, _ = await fetch_district_weather(
                    slug=d.slug,
                    lat=d.lat,
                    lon=d.lon,
                    zone=d.zone,
                    elevation_m=d.elevation_m,
                )
                prob, level = predict(
                    raw_features,
                    model_path=settings.model_path,
                    threshold_medium=settings.threshold_medium,
                    threshold_high=settings.threshold_high,
                )
                snap = RiskSnapshot(
                    district_id=d.id,
                    probability=prob,
                    level=level,
                    features_json=json.dumps(raw_features),
                )
                db.add(snap)
                db.commit()

                if LEVEL_RANK.get(level, 0) >= 1:
                    alerts.append((d, level, prob))
            except Exception as exc:
                logger.error("Error processing district %s: %s", d.slug, exc)
        sent = dispatch_digest(db, alerts)
        logger.info("Cycle done: %d alerting districts, %d digest emails sent", len(alerts), sent)
    finally:
        db.close()


def scheduled_job() -> None:
    asyncio.run(run_collection_cycle())


if __name__ == "__main__":
    from apscheduler.schedulers.blocking import BlockingScheduler  # dev-only dependency

    scheduler = BlockingScheduler(timezone="Asia/Kolkata")
    scheduler.add_job(scheduled_job, "interval", minutes=15, id="karnataka_flood_cycle")
    logger.info("Starting FloodWatch Karnataka 15-minute scheduler...")
    scheduled_job()
    scheduler.start()
