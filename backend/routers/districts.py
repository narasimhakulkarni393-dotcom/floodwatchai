"""Districts listing and GeoJSON endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.geo_utils import load_karnataka_geojson
from backend.models import District
from backend.schemas import DistrictOut

router = APIRouter(tags=["districts"])


@router.get("/districts", response_model=list[DistrictOut])
def list_districts(db: Session = Depends(get_db)):
    return db.query(District).order_by(District.name_en.asc()).all()


@router.get("/districts/geojson")
def get_districts_geojson():
    return load_karnataka_geojson()
