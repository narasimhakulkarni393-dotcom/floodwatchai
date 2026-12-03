"""ML prediction endpoint."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.models import District
from backend.schemas import PredictRequest, PredictResponse
from model.predict import predict as run_predict

router = APIRouter(tags=["predict"])


@router.post("/predict", response_model=PredictResponse)
def predict_flood_risk(payload: PredictRequest, db: Session = Depends(get_db)):
    district = db.query(District).filter(District.slug == payload.district_slug).first()
    if not district:
        raise HTTPException(status_code=404, detail="District not found in Karnataka")

    settings = get_settings()
    raw = payload.model_dump()
    raw["zone"] = district.zone
    raw["elevation_m"] = district.elevation_m

    prob, level = run_predict(
        raw,
        model_path=settings.model_path,
        threshold_medium=settings.threshold_medium,
        threshold_high=settings.threshold_high,
    )
    return PredictResponse(district_slug=district.slug, probability=prob, level=level)
