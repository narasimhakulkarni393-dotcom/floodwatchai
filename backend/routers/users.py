"""User profile, Karnataka-validated location, and alert preference endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from backend.auth import get_current_user
from backend.database import get_db
from backend.geo_utils import find_karnataka_district
from backend.models import AlertLog, District, Location, User
from backend.routers.auth_routes import _serialize_user
from backend.schemas import LocationIn, PreferencesIn, PreferencesOut, UserOut, UserProfileUpdate

router = APIRouter(prefix="/me", tags=["users"])


@router.get("", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return _serialize_user(user)


@router.put("", response_model=UserOut)
def update_me(
    payload: UserProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.display_name is not None:
        user.display_name = payload.display_name
    if payload.language is not None:
        user.language = payload.language
    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@router.put("/location", response_model=UserOut)
def set_location(
    payload: LocationIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    district = None
    lat = payload.lat
    lon = payload.lon

    if payload.district_slug:
        district = db.query(District).filter(District.slug == payload.district_slug).first()
        if not district:
            raise HTTPException(
                status_code=400,
                detail="FloodWatch currently covers Karnataka only",
            )
        if lat is None or lon is None:
            lat, lon = district.lat, district.lon
    elif lat is not None and lon is not None:
        slug = find_karnataka_district(lat, lon)
        if not slug:
            raise HTTPException(
                status_code=400,
                detail="FloodWatch currently covers Karnataka only",
            )
        district = db.query(District).filter(District.slug == slug).first()
    else:
        raise HTTPException(status_code=400, detail="Provide district_slug or lat/lon")

    if not payload.is_primary and len(user.locations) >= 5:
        raise HTTPException(
            status_code=400,
            detail="Maximum of 5 subscribed Karnataka locations allowed",
        )

    if payload.is_primary:
        for existing in user.locations:
            if existing.is_primary:
                existing.district_id = district.id
                existing.lat = lat
                existing.lon = lon
                existing.label = payload.label
                db.commit()
                db.refresh(user)
                return _serialize_user(user)

    db.add(
        Location(
            user_id=user.id,
            district_id=district.id,
            label=payload.label,
            lat=lat,
            lon=lon,
            is_primary=payload.is_primary,
        )
    )
    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@router.put("/preferences", response_model=PreferencesOut)
def update_preferences(
    payload: PreferencesIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = user.preference
    pref.min_level = payload.min_level
    pref.email_enabled = payload.email_enabled
    pref.cooldown_hours = payload.cooldown_hours
    if payload.email_enabled:
        pref.unsubscribed = False
    db.commit()
    db.refresh(pref)
    return PreferencesOut(
        min_level=pref.min_level,
        email_enabled=pref.email_enabled,
        cooldown_hours=pref.cooldown_hours,
        unsubscribed=pref.unsubscribed,
    )


@router.delete("/locations/{location_id}", response_model=UserOut)
def remove_location(
    location_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    loc = next((x for x in user.locations if x.id == location_id), None)
    if loc is None:
        raise HTTPException(status_code=404, detail="Location not found")
    if loc.is_primary:
        raise HTTPException(status_code=400, detail="Change your primary district instead of removing it")
    db.delete(loc)
    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@router.delete("", status_code=204)
def delete_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete the account and all its data (locations, preferences, alert history)."""
    db.query(AlertLog).filter(AlertLog.user_id == user.id).delete()
    db.delete(user)  # locations + preference cascade via ORM
    db.commit()
    return Response(status_code=204)
