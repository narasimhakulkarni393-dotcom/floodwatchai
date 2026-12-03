"""Vercel Cron entrypoint: runs one collect -> predict -> alert cycle."""

from __future__ import annotations

import os

from fastapi import APIRouter, Header, HTTPException

from scheduler.jobs import run_collection_cycle

router = APIRouter(prefix="/cron", tags=["cron"])


@router.get("/collect", include_in_schema=False)
async def cron_collect(authorization: str | None = Header(default=None)):
    # Vercel Cron sends "Authorization: Bearer $CRON_SECRET"
    secret = os.environ.get("CRON_SECRET")
    if not secret or authorization != f"Bearer {secret}":
        raise HTTPException(status_code=401, detail="Unauthorized")
    await run_collection_cycle()
    return {"status": "ok"}


@router.get("/email-config", include_in_schema=False)
def cron_email_config(authorization: str | None = Header(default=None)):
    """Report SMTP setup shape (never the secret itself) to debug delivery."""
    secret = os.environ.get("CRON_SECRET")
    if not secret or authorization != f"Bearer {secret}":
        raise HTTPException(status_code=401, detail="Unauthorized")
    from backend.config import get_settings

    s = get_settings()
    return {
        "smtp_user_domain": s.smtp_user.strip().rsplit("@", 1)[-1] if s.smtp_user else None,
        "smtp_user_matches_from": s.smtp_user.strip().lower() == s.email_from.strip().lower(),
        "password_length": len(s.smtp_password.replace(" ", "").strip()),
        "port": s.smtp_port,
    }
