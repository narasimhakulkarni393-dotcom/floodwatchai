"""Risk snapshot endpoints for Karnataka map and district detail pages."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import District, RiskSnapshot
from backend.schemas import RiskSnapshotOut

router = APIRouter(prefix="/risk", tags=["risk"])


@router.get("/karnataka", response_model=list[RiskSnapshotOut])
def get_karnataka_risk(db: Session = Depends(get_db)):
    """Return latest risk snapshot for each of the 31 Karnataka districts."""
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
                )
            )
    return results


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
