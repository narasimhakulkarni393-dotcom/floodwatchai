"""Risk snapshot endpoints for Karnataka map and district detail pages."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import AlertLog, District, RiskSnapshot
from backend.schemas import RiskSnapshotOut

router = APIRouter(prefix="/risk", tags=["risk"])


@router.get("/karnataka", response_model=list[RiskSnapshotOut])
def get_karnataka_risk(db: Session = Depends(get_db)):
    """Return latest risk snapshot for each of the 31 Karnataka districts."""
    _refresh_if_stale(db)
    districts = db.query(District).order_by(District.name_en.asc()).all()
    results: list[RiskSnapshotOut] = []
    for d in districts:
        snap = (
            db.query(RiskSnapshot)
            .filter(RiskSnapshot.district_id == d.id)
            .order_by(desc(RiskSnapshot.created_at))
            .first()
        )
        if snap:
            results.append(
                RiskSnapshotOut(
                    district_slug=d.slug,
                    district_name_en=d.name_en,
                    district_name_kn=d.name_kn,
                    zone=d.zone,
                    probability=snap.probability,
                    level=snap.level,
                    created_at=snap.created_at,
                    features=_features(snap),
                )
            )
    return results


def _features(snap: RiskSnapshot) -> dict | None:
    try:
        return json.loads(snap.features_json or "{}") or None
    except ValueError:
        return None


@router.get("/stats/summary")
def risk_stats(db: Session = Depends(get_db)):
    """Live stats for the home page strip. Values are null when unknown, never invented."""
    latest = db.query(func.max(RiskSnapshot.created_at)).scalar()
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    sent = db.query(func.count(AlertLog.id)).filter(
        AlertLog.status == "sent", AlertLog.created_at >= week_ago
    ).scalar()
    return {
        "districts_monitored": db.query(func.count(District.id)).scalar(),
        "last_update": latest.isoformat() if latest else None,
        "alerts_sent_week": int(sent or 0),
    }


@router.get("/model/info")
def model_info():
    """Validation metrics straight from model/artifacts/validation.json (audit output)."""
    path = Path(__file__).resolve().parents[2] / "model" / "artifacts" / "validation.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Validation results unavailable")
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        "source_file": "model/artifacts/validation.json",
        "training_data": data["data"]["source"],
        "model": data["data"]["saved_model"],
        "test_metrics": data["test_overall"]["current_model"],
        "logistic_baseline": data["test_overall"]["baseline_logistic_regression"],
    }


def _refresh_if_stale(db: Session, max_age_minutes: int = 15) -> None:
    """Collect fresh data when snapshots are missing or old.

    shortcut: serverless /tmp SQLite is per-instance, so the cron alone can't keep every
    instance filled; move to a hosted DATABASE_URL to make this a no-op most of the time.
    """
    latest = db.query(func.max(RiskSnapshot.created_at)).scalar()
    if latest is not None:
        if latest.tzinfo is None:
            latest = latest.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) - latest < timedelta(minutes=max_age_minutes):
            return
    from scheduler.jobs import run_collection_cycle

    asyncio.run(run_collection_cycle())  # sync route runs in a worker thread, no loop here
    db.expire_all()


@router.get("/{district_slug}", response_model=RiskSnapshotOut)
def get_district_risk(district_slug: str, db: Session = Depends(get_db)):
    d = db.query(District).filter(District.slug == district_slug).first()
    if not d:
        raise HTTPException(status_code=404, detail="District not found in Karnataka")
    snap = (
        db.query(RiskSnapshot)
        .filter(RiskSnapshot.district_id == d.id)
        .order_by(desc(RiskSnapshot.created_at))
        .first()
    )
    if not snap:
        raise HTTPException(status_code=404, detail="No risk snapshot available yet")
    return RiskSnapshotOut(
        district_slug=d.slug,
        district_name_en=d.name_en,
        district_name_kn=d.name_kn,
        zone=d.zone,
        probability=snap.probability,
        level=snap.level,
        created_at=snap.created_at,
        features=_features(snap),
    )


@router.get("/{district_slug}/history", response_model=list[RiskSnapshotOut])
def get_district_risk_history(
    district_slug: str,
    limit: int = Query(default=48, ge=1, le=200),
    db: Session = Depends(get_db),
):
    d = db.query(District).filter(District.slug == district_slug).first()
    if not d:
        raise HTTPException(status_code=404, detail="District not found in Karnataka")
    snaps = (
        db.query(RiskSnapshot)
        .filter(RiskSnapshot.district_id == d.id)
        .order_by(desc(RiskSnapshot.created_at))
        .limit(limit)
        .all()
    )
    return [
        RiskSnapshotOut(
            district_slug=d.slug,
            district_name_en=d.name_en,
            district_name_kn=d.name_kn,
            zone=d.zone,
            probability=s.probability,
            level=s.level,
            created_at=s.created_at,
        )
        for s in snaps
    ]
