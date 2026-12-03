"""Alert history, test-alert, and one-click unsubscribe endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.auth import get_current_user, verify_unsubscribe_token
from backend.database import get_db
from backend.models import AlertLog, District, Preference, User
from backend.schemas import AlertLogOut

router = APIRouter(tags=["alerts"])


@router.get("/alerts", response_model=list[AlertLogOut])
def list_my_alerts(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AlertLog)
        .filter(AlertLog.user_id == user.id)
        .order_by(desc(AlertLog.created_at))
        .limit(50)
        .all()
    )
    districts = {d.id: d.slug for d in db.query(District).all()}
    return [
        AlertLogOut(
            id=log.id,
            district_slug=districts.get(log.district_id, "unknown"),
            level=log.level,
            channel=log.channel,
            status=log.status,
            created_at=log.created_at,
        )
        for log in logs
    ]


@router.post("/alerts/test")
def send_test_alert(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not user.email_verified:
        raise HTTPException(
            status_code=400,
            detail="Please verify your email address before enabling alerts.",
        )
    if not user.locations:
        raise HTTPException(status_code=400, detail="Set a Karnataka district first.")

    from scheduler.alert_engine import send_alert_to_user

    loc = user.locations[0]
    result = send_alert_to_user(
        db=db,
        user=user,
        district=loc.district,
        level="Medium",
        probability=0.55,
        is_test=True,
    )
    return {"status": result.status, "message_id": result.provider_message_id}


@router.get("/unsubscribe", response_class=HTMLResponse)
def unsubscribe(token: str = Query(...), db: Session = Depends(get_db)):
    user_id = verify_unsubscribe_token(token)
    pref = db.query(Preference).filter(Preference.user_id == user_id).first()
    if not pref:
        raise HTTPException(status_code=404, detail="Preference record not found")
    pref.unsubscribed = True
    pref.email_enabled = False
    db.commit()
    return HTMLResponse(
        content=(
            "<html><body style='font-family:sans-serif;background:#F7F5F0;color:#1F2328;padding:40px;'>"
            "<h2>FloodWatch Karnataka</h2>"
            "<p>You have been unsubscribed from flood alert emails.</p>"
            "<p><a href='/'>Return to FloodWatch Karnataka</a></p>"
            "</body></html>"
        )
    )
