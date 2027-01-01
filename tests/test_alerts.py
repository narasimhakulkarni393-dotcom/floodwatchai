"""Tests for alert cooldown, hysteresis, escalation, and deduplication."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.auth import create_unsubscribe_token
from backend.database import Base
from backend.models import AlertLog, District, Preference, User
from scheduler.alert_engine import should_send_alert


def _setup_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_cooldown_and_escalation():
    db = _setup_db()
    d = District(
        slug="kodagu", name_en="Kodagu", name_kn="ಕೊಡಗು",
        zone="malnad", lat=12.42, lon=75.73, elevation_m=1150,
    )
    u = User(firebase_uid="u1", email="u1@example.com", email_verified=True, language="en")
    db.add_all([d, u])
    db.flush()
    db.add(
        Preference(
            user_id=u.id, min_level="Medium", email_enabled=True,
            cooldown_hours=6, unsubscribed=False,
            unsubscribe_token=create_unsubscribe_token(u.id),
        )
    )
    db.commit()

    now = datetime.now(timezone.utc)
    assert should_send_alert(db, u, d, "Medium", 0.55, now=now) is True

    db.add(AlertLog(user_id=u.id, district_id=d.id, level="Medium", status="sent", created_at=now))
    db.commit()

    # Inside cooldown at same level -> blocked
    assert should_send_alert(db, u, d, "Medium", 0.58, now=now + timedelta(hours=2)) is False
    # Escalation to High inside cooldown -> allowed
    assert should_send_alert(db, u, d, "High", 0.80, now=now + timedelta(hours=2)) is True
    # After cooldown -> allowed
    assert should_send_alert(db, u, d, "Medium", 0.55, now=now + timedelta(hours=7)) is True

    # Just after a High alert, a falling risk stays quiet; a day later it is a new event
    high_at = now + timedelta(hours=8)
    db.add(
        AlertLog(user_id=u.id, district_id=d.id, level="High", status="sent", created_at=high_at)
    )
    db.commit()
    assert should_send_alert(db, u, d, "Medium", 0.50, now=high_at + timedelta(hours=7)) is False
    assert should_send_alert(db, u, d, "Medium", 0.50, now=high_at + timedelta(hours=25)) is True
