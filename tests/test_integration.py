"""Integration test: heavy rain in Kodagu -> High -> 1 email to Kodagu user, 0 to Bengaluru, no duplicate inside cooldown."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.auth import create_unsubscribe_token
from backend.database import Base
from backend.models import AlertLog, District, Location, Preference, User
from scheduler.alert_engine import dispatch_alerts_for_district


class MockEmailProvider:
    def __init__(self):
        self.sent = []

    def send(self, to_email: str, subject: str, html_body: str, text_body: str) -> str:
        self.sent.append({"to": to_email, "subject": subject, "html": html_body})
        return f"mock-{len(self.sent)}"


def test_kodagu_flood_alert_integration():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()

    kodagu = District(slug="kodagu", name_en="Kodagu", name_kn="ಕೊಡಗು", zone="malnad", lat=12.42, lon=75.73, elevation_m=1150)
    blr = District(slug="bengaluru-urban", name_en="Bengaluru Urban", name_kn="ಬೆಂಗಳೂರು ನಗರ", zone="urban_flooding", lat=12.97, lon=77.59, elevation_m=920)
    db.add_all([kodagu, blr])
    db.flush()

    u_kodagu = User(firebase_uid="k1", email="kodagu@example.com", email_verified=True, language="kn")
    u_blr = User(firebase_uid="b1", email="blr@example.com", email_verified=True, language="en")
    db.add_all([u_kodagu, u_blr])
    db.flush()

    db.add(Preference(user_id=u_kodagu.id, min_level="Medium", email_enabled=True, cooldown_hours=6, unsubscribed=False, unsubscribe_token=create_unsubscribe_token(u_kodagu.id)))
    db.add(Preference(user_id=u_blr.id, min_level="Medium", email_enabled=True, cooldown_hours=6, unsubscribed=False, unsubscribe_token=create_unsubscribe_token(u_blr.id)))
    db.add(Location(user_id=u_kodagu.id, district_id=kodagu.id, label="Home", lat=12.42, lon=75.73, is_primary=True))
    db.add(Location(user_id=u_blr.id, district_id=blr.id, label="Home", lat=12.97, lon=77.59, is_primary=True))
    db.commit()

    mock_provider = MockEmailProvider()
    sent_1 = dispatch_alerts_for_district(db, kodagu, "High", 0.88, provider=mock_provider)
    assert sent_1 == 1
    assert len(mock_provider.sent) == 1
    assert mock_provider.sent[0]["to"] == "kodagu@example.com"
    assert "ಕೊಡಗು" in mock_provider.sent[0]["subject"]

    # Second dispatch inside cooldown -> 0 emails sent
    sent_2 = dispatch_alerts_for_district(db, kodagu, "High", 0.90, provider=mock_provider)
    assert sent_2 == 0
    assert db.query(AlertLog).count() == 1
