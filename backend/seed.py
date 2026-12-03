"""Seed all 31 Karnataka districts into the database."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from backend.models import District

DISTRICTS_JSON = Path(__file__).resolve().parents[1] / "data" / "karnataka_districts.json"


def seed_districts(db: Session) -> int:
    """Idempotently insert or update all 31 Karnataka districts."""
    with open(DISTRICTS_JSON, encoding="utf-8") as f:
        items = json.load(f)

    count = 0
    for item in items:
        existing = db.query(District).filter(District.slug == item["slug"]).first()
        if existing:
            existing.name_en = item["name_en"]
            existing.name_kn = item["name_kn"]
            existing.zone = item["zone"]
            existing.lat = item["lat"]
            existing.lon = item["lon"]
            existing.elevation_m = item["elevation_m"]
        else:
            db.add(District(**item))
            count += 1
    db.commit()
    return count
