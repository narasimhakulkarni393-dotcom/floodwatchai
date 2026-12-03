"""Firebase session initialization endpoint."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from backend.auth import bearer_scheme, create_unsubscribe_token, verify_firebase_token
from backend.database import get_db
from backend.models import Preference, User
from backend.schemas import UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/session", response_model=UserOut)
def create_or_sync_session(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    if creds is None or not creds.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Firebase ID token",
        )
    claims = verify_firebase_token(creds.credentials)
    uid = claims.get("uid") or claims.get("sub")
    email = claims.get("email")
    if not uid or not email:
        raise HTTPException(status_code=400, detail="Invalid token claims")

    user = db.query(User).filter(User.firebase_uid == uid).first()
    if not user:
        user = User(
            firebase_uid=uid,
            email=email,
            display_name=claims.get("name", ""),
            email_verified=bool(claims.get("email_verified", False)),
            language="en",
        )
        db.add(user)
        db.flush()
        pref = Preference(
            user_id=user.id,
            min_level="Medium",
            email_enabled=True,
            cooldown_hours=6,
            unsubscribed=False,
            unsubscribe_token=create_unsubscribe_token(user.id),
        )
        db.add(pref)
    else:
        user.email_verified = bool(claims.get("email_verified", user.email_verified))
        if claims.get("name") and not user.display_name:
            user.display_name = claims["name"]

    db.commit()
    db.refresh(user)
    return _serialize_user(user)


def _serialize_user(user: User) -> UserOut:
    from backend.schemas import LocationOut, PreferencesOut

    locs = [
        LocationOut(
            id=loc.id,
            district_slug=loc.district.slug,
            district_name_en=loc.district.name_en,
            district_name_kn=loc.district.name_kn,
            label=loc.label,
            lat=loc.lat,
            lon=loc.lon,
            is_primary=loc.is_primary,
        )
        for loc in user.locations
    ]
    pref = None
    if user.preference:
        pref = PreferencesOut(
            min_level=user.preference.min_level,
            email_enabled=user.preference.email_enabled,
            cooldown_hours=user.preference.cooldown_hours,
            unsubscribed=user.preference.unsubscribed,
        )
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        email_verified=user.email_verified,
        language=user.language,
        locations=locs,
        preference=pref,
    )
