"""Firebase Authentication verification and signed unsubscribe tokens."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import firebase_admin
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.models import User

bearer_scheme = HTTPBearer(auto_error=False)
logger = logging.getLogger("floodwatch.auth")


def init_firebase() -> None:
    """Initialize firebase-admin once if credentials are configured."""
    if firebase_admin._apps:
        return
    settings = get_settings()
    cred_path = settings.firebase_credentials_path
    if cred_path and Path(cred_path).exists():
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    elif settings.firebase_project_id:
        firebase_admin.initialize_app(options={"projectId": settings.firebase_project_id})


def verify_firebase_token(id_token: str) -> dict[str, Any]:
    """Verify a Firebase ID token and return decoded claims."""
    settings = get_settings()
    try:
        if settings.firebase_credentials_path and Path(settings.firebase_credentials_path).exists():
            init_firebase()
            return firebase_auth.verify_id_token(id_token, clock_skew_seconds=10)
        # No service account (e.g. Vercel): verify against Google's public certs directly,
        # since firebase-admin would otherwise demand Application Default Credentials.
        pid = settings.firebase_project_id
        if not pid:
            raise ValueError("FIREBASE_PROJECT_ID is not configured")
        claims = google_id_token.verify_firebase_token(
            id_token, google_requests.Request(), audience=pid, clock_skew_in_seconds=10
        )
        if claims.get("iss") != f"https://securetoken.google.com/{pid}" or not claims.get("sub"):
            raise ValueError("Token issuer/subject mismatch")
        return claims
    except Exception as exc:
        logger.warning("Firebase token verification failed: %s: %s", type(exc).__name__, exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency that resolves the authenticated User from Firebase Bearer token."""
    if creds is None or not creds.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    claims = verify_firebase_token(creds.credentials)
    uid = claims.get("uid") or claims.get("sub")
    user = db.query(User).filter(User.firebase_uid == uid).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User session not initialized. Call POST /api/v1/auth/session first.",
        )
    return user


def create_unsubscribe_token(user_id: int) -> str:
    """Create a signed, URL-safe unsubscribe token."""
    settings = get_settings()
    serializer = URLSafeTimedSerializer(settings.secret_key, salt="unsubscribe")
    return serializer.dumps({"user_id": user_id})


def verify_unsubscribe_token(token: str, max_age_seconds: int = 60 * 60 * 24 * 365) -> int:
    """Verify a signed unsubscribe token and return user_id."""
    settings = get_settings()
    serializer = URLSafeTimedSerializer(settings.secret_key, salt="unsubscribe")
    try:
        data = serializer.loads(token, max_age=max_age_seconds)
        return int(data["user_id"])
    except (BadSignature, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired unsubscribe token",
        ) from exc
