"""Alert engine: hysteresis, cooldown, deduplication, retries, and bilingual emails."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.models import AlertLog, District, Location, Preference, User
from scheduler.email_provider import EmailProvider, get_email_provider

LEVEL_RANK = {"Low": 0, "Medium": 1, "High": 2}

ZONE_SAFETY_TIPS_EN = {
    "coastal": [
        "Avoid coastal roads, river mouths (Netravati, Kali, Sharavathi), and low-lying bridges.",
        "Follow IMD Bengaluru and district administration advisories for fishermen and coastal residents.",
        "Keep emergency documents and battery-powered lights ready.",
    ],
    "malnad": [
        "Stay alert for landslides and tree falls on ghat roads (Kodagu, Chikkamagaluru, Hassan, Shivamogga).",
        "Avoid crossing swollen streams or coffee/areca estate culverts.",
        "Move to a safer elevated shelter if water enters ground floors.",
    ],
    "north_river_basin": [
        "Monitor reservoir outflow updates for Almatti, Narayanpur, and Tungabhadra dams.",
        "Move livestock and valuables away from Krishna, Bhima, Ghataprabha, and Malaprabha floodplains.",
        "Do not drive or walk through flooded causeways.",
    ],
    "urban_flooding": [
        "Avoid underpasses, lake-bed roads, and overflowing storm-water drains (rajakaluves).",
        "Switch off main electrical supply if water enters your home.",
        "Use BBMP / district control room helplines for waterlogging assistance.",
    ],
    "south_interior": [
        "Check Cauvery, KRS, and Kabini downstream advisories if living near riverbanks.",
        "Avoid flooded rural roads and low-lying tank bunds.",
        "Keep emergency contact numbers and drinking water stocked.",
    ],
}

ZONE_SAFETY_TIPS_KN = {
    "coastal": [
        "ಕರಾವಳಿ ರಸ್ತೆಗಳು, ನದಿ ಮುಖಜ ಭೂಮಿ (ನೇತ್ರಾವತಿ, ಕಾಳಿ, ಶರಾವತಿ) ಮತ್ತು ತಗ್ಗು ಸೇತುವೆಗಳಿಂದ ದೂರವಿರಿ.",
        "IMD ಬೆಂಗಳೂರು ಮತ್ತು ಜಿಲ್ಲಾಡಳಿತದ ಮೀನುಗಾರರ ಎಚ್ಚರಿಕೆಗಳನ್ನು ಪಾಲಿಸಿ.",
        "ಅಗತ್ಯ ದಾಖಲೆಗಳು ಮತ್ತು ಬ್ಯಾಟರಿ ದೀಪಗಳನ್ನು ಸಿದ್ಧವಾಗಿಟ್ಟುಕೊಳ್ಳಿ.",
    ],
    "malnad": [
        "ಘಟ್ಟ ರಸ್ತೆಗಳಲ್ಲಿ ಭೂಕುಸಿತ ಮತ್ತು ಮರ ಬೀಳುವ ಅಪಾಯದ ಬಗ್ಗೆ ಎಚ್ಚರದಿಂದಿರಿ.",
        "ಉಕ್ಕಿ ಹರಿಯುವ ಹಳ್ಳಗಳು ಅಥವಾ ತೋಟದ ಸೇತುವೆಗಳನ್ನು ದಾಟಬೇಡಿ.",
        "ಮನೆಗೆ ನೀರು ನುಗ್ಗಿದರೆ ಸುರಕ್ಷಿತ ಎತ್ತರದ ಸ್ಥಳಕ್ಕೆ ತೆರಳಿ.",
    ],
    "north_river_basin": [
        "ಆಲಮಟ್ಟಿ, ನಾರಾಯಣಪುರ ಮತ್ತು ತುಂಗಭದ್ರಾ ಜಲಾಶಯಗಳ ಹೊರಹರಿವು ಮಾಹಿತಿಯನ್ನು ಗಮನಿಸಿ.",
        "ಕೃಷ್ಣಾ, ಭೀಮಾ, ಘಟಪ್ರಭಾ ಮತ್ತು ಮಲಪ್ರಭಾ ನದಿ ತೀರದಿಂದ ಜಾನುವಾರುಗಳನ್ನು ಸುರಕ್ಷಿತ ಸ್ಥಳಕ್ಕೆ ಸ್ಥಳಾಂತರಿಸಿ.",
        "ನೀರು ತುಂಬಿದ ರಸ್ತೆಗಳಲ್ಲಿ ವಾಹನ ಚಲಾಯಿಸಬೇಡಿ.",
    ],
    "urban_flooding": [
        "ಅಂಡರ್‌ಪಾಸ್‌ಗಳು, ಕೆರೆ ಪ್ರದೇಶದ ರಸ್ತೆಗಳು ಮತ್ತು ರಾಜಕಾಲುವೆಗಳ ಬಳಿ ಹೋಗಬೇಡಿ.",
        "ಮನೆಗೆ ನೀರು ನುಗ್ಗಿದರೆ ಮುಖ್ಯ ವಿದ್ಯುತ್ ಸಂಪರ್ಕವನ್ನು ಆಫ್ ಮಾಡಿ.",
        "ಸಹಾಯಕ್ಕಾಗಿ ಜಿಲ್ಲಾ ನಿಯಂತ್ರಣ ಕೊಠಡಿ ಸಂಖ್ಯೆಗೆ ಕರೆ ಮಾಡಿ.",
    ],
    "south_interior": [
        "ಕಾವೇರಿ, ಕೆಆರ್‌ಎಸ್ ಮತ್ತು ಕಬಿನಿ ನದಿ ತೀರದ ಪ್ರದೇಶಗಳಲ್ಲಿ ಮುನ್ನೆಚ್ಚರಿಕೆ ವಹಿಸಿ.",
        "ನೀರು ತುಂಬಿದ ಗ್ರಾಮೀಣ ರಸ್ತೆಗಳು ಮತ್ತು ಕೆರೆ ಏರಿಗಳಿಂದ ದೂರವಿರಿ.",
        "ತುರ್ತು ಸಹಾಯವಾಣಿ ಸಂಖ್ಯೆಗಳು ಮತ್ತು ಕುಡಿಯುವ ನೀರನ್ನು ಸಿದ್ಧವಾಗಿಡಿ.",
    ],
}


def should_send_alert(
    db: Session,
    user: User,
    district: District,
    new_level: str,
    probability: float,
    now: datetime | None = None,
) -> bool:
    """Evaluate preferences, verification, hysteresis, cooldown, and escalation."""
    if not user.email_verified:
        return False
    pref: Preference | None = user.preference
    if not pref or not pref.email_enabled or pref.unsubscribed:
        return False

    if LEVEL_RANK.get(new_level, 0) < LEVEL_RANK.get(pref.min_level, 1):
        return False

    settings = get_settings()
    now = now or datetime.now(timezone.utc)

    last_sent = (
        db.query(AlertLog)
        .filter(
            AlertLog.user_id == user.id,
            AlertLog.district_id == district.id,
            AlertLog.status == "sent",
        )
        .order_by(desc(AlertLog.created_at))
        .first()
    )
    if not last_sent:
        return True

    last_time = last_sent.created_at
    if last_time.tzinfo is None:
        last_time = last_time.replace(tzinfo=timezone.utc)

    # Escalation bypasses cooldown (e.g. Medium -> High)
    if LEVEL_RANK.get(new_level, 0) > LEVEL_RANK.get(last_sent.level, 0):
        return True

    # Hysteresis: if already High, only re-alert after cooldown if still >= hysteresis_clear
    if last_sent.level == "High" and probability < settings.hysteresis_clear:
        return False

    cooldown_end = last_time + timedelta(hours=pref.cooldown_hours)
    return now >= cooldown_end


def render_alert_email(
    user: User,
    district: District,
    level: str,
    probability: float,
) -> tuple[str, str, str]:
    """Render (subject, html_body, text_body) in English or Kannada."""
    settings = get_settings()
    lang = user.language if user.language in ("en", "kn") else "en"
    color = {"Low": "#2E7D32", "Medium": "#C77700", "High": "#B3261E"}.get(level, "#C77700")

    unsub_token = user.preference.unsubscribe_token if user.preference else ""
    unsub_url = f"{settings.site_url.rstrip('/')}/api/v1/unsubscribe?token={unsub_token}"
    dash_url = f"{settings.site_url.rstrip('/')}/dashboard"

    if lang == "kn":
        d_name = district.name_kn
        subject = f"⚠ Flood Warning: {level} risk in {district.name_en} ({d_name})"
        tips = ZONE_SAFETY_TIPS_KN.get(district.zone, ZONE_SAFETY_TIPS_KN["south_interior"])
        tips_html = "".join(f"<li>{t}</li>" for t in tips)
        tips_txt = "\n".join(f"- {t}" for t in tips)
        html_body = f"""
        <html><body style="font-family:'Noto Sans Kannada',sans-serif;background:#F7F5F0;color:#1F2328;padding:24px;">
          <div style="max-width:600px;margin:0 auto;background:#FFFFFF;border:1px solid #E6E1D6;padding:24px;">
            <h2 style="color:#1F4D3A;margin-top:0;">FloodWatch Karnataka — ಪ್ರವಾಹ ಎಚ್ಚರಿಕೆ</h2>
            <p style="display:inline-block;background:{color};color:#FFFFFF;padding:6px 12px;font-weight:bold;">
              {level} Risk ({int(probability * 100)}%)
            </p>
            <p><strong>ಜಿಲ್ಲೆ:</strong> {d_name} ({district.name_en}) | <strong>ವಲಯ:</strong> {district.zone}</p>
            <p><strong>ಸುರಕ್ಷತಾ ಕ್ರಮಗಳು:</strong></p>
            <ul>{tips_html}</ul>
            <p><strong>ತುರ್ತು ಸಹಾಯವಾಣಿ:</strong> ರಾಷ್ಟ್ರೀಯ: {settings.helpline_national} | ರಾಜ್ಯ: {settings.helpline_state_disaster} | ಜಿಲ್ಲಾ ನಿಯಂತ್ರಣ: {settings.helpline_district_control} | NDRF: {settings.helpline_ndrf}</p>
            <p><a href="{dash_url}" style="color:#1F4D3A;font-weight:bold;">ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ನೋಡಿ</a></p>
            <hr style="border:none;border-top:1px solid #E6E1D6;">
            <p style="font-size:12px;color:#555;">
              ಹಕ್ಕುತ್ಯಾಗ: ಇದು AI ಆಧಾರಿತ ಮುನ್ಸೂಚನೆಯಾಗಿದೆ, ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಎಚ್ಚರಿಕೆಯಲ್ಲ. ಅಧಿಕೃತ ಮಾಹಿತಿಗಾಗಿ KSNDMC ಮತ್ತು IMD ಬೆಂಗಳೂರು ಗಮನಿಸಿ.
              <br><a href="{unsub_url}">ಅಲರ್ಟ್‌ಗಳಿಂದ ಅನ್‌ಸಬ್‌ಸ್ಕ್ರೈಬ್ ಮಾಡಿ</a>
            </p>
          </div>
        </body></html>
        """
        text_body = (
            f"FloodWatch Karnataka - {level} Risk ({int(probability * 100)}%) in {d_name}\n\n"
            f"Safety Actions:\n{tips_txt}\n\n"
            f"Helplines: {settings.helpline_national}, {settings.helpline_state_disaster}, {settings.helpline_district_control}\n"
            f"Dashboard: {dash_url}\nUnsubscribe: {unsub_url}\n"
        )
    else:
        subject = f"⚠ Flood Warning: {level} risk in {district.name_en}"
        tips = ZONE_SAFETY_TIPS_EN.get(district.zone, ZONE_SAFETY_TIPS_EN["south_interior"])
        tips_html = "".join(f"<li>{t}</li>" for t in tips)
        tips_txt = "\n".join(f"- {t}" for t in tips)
        html_body = f"""
        <html><body style="font-family:Inter,Arial,sans-serif;background:#F7F5F0;color:#1F2328;padding:24px;">
          <div style="max-width:600px;margin:0 auto;background:#FFFFFF;border:1px solid #E6E1D6;padding:24px;">
            <h2 style="color:#1F4D3A;margin-top:0;">FloodWatch Karnataka — Flood Early Warning</h2>
            <p style="display:inline-block;background:{color};color:#FFFFFF;padding:6px 12px;font-weight:bold;">
              {level} Risk ({int(probability * 100)}%)
            </p>
            <p><strong>District:</strong> {district.name_en} | <strong>Zone:</strong> {district.zone} | <strong>Window:</strong> Next 24–48 hours</p>
            <p><strong>Recommended Safety Actions:</strong></p>
            <ul>{tips_html}</ul>
            <p><strong>Emergency Helplines:</strong> National: {settings.helpline_national} | Karnataka State: {settings.helpline_state_disaster} | District Control: {settings.helpline_district_control} | NDRF: {settings.helpline_ndrf}</p>
            <p><a href="{dash_url}" style="color:#1F4D3A;font-weight:bold;">Open Dashboard</a></p>
            <hr style="border:none;border-top:1px solid #E6E1D6;">
            <p style="font-size:12px;color:#555;">
              Disclaimer: This is an AI-based prediction and not an official government warning. Always verify with KSNDMC, KSDMA, and IMD Bengaluru.
              <br><a href="{unsub_url}">Unsubscribe from FloodWatch alerts</a>
            </p>
          </div>
        </body></html>
        """
        text_body = (
            f"FloodWatch Karnataka - {level} Risk ({int(probability * 100)}%) in {district.name_en}\n\n"
            f"Recommended Safety Actions:\n{tips_txt}\n\n"
            f"Emergency Helplines: National {settings.helpline_national}, State {settings.helpline_state_disaster}, District {settings.helpline_district_control}\n"
            f"Dashboard: {dash_url}\nUnsubscribe: {unsub_url}\n"
        )
    return subject, html_body, text_body


def send_alert_to_user(
    db: Session,
    user: User,
    district: District,
    level: str,
    probability: float,
    provider: EmailProvider | None = None,
    is_test: bool = False,
) -> AlertLog:
    """Send email with exponential backoff and persist result in alert_log."""
    provider = provider or get_email_provider()
    subject, html_body, text_body = render_alert_email(user, district, level, probability)
    if is_test:
        subject = f"[TEST] {subject}"

    last_error = None
    msg_id = None
    status = "failed"
    for attempt in range(3):
        try:
            msg_id = provider.send(user.email, subject, html_body, text_body)
            status = "sent"
            last_error = None
            break
        except Exception as exc:
            last_error = str(exc)
            if attempt < 2:
                time.sleep(0.5 * (2**attempt))

    log = AlertLog(
        user_id=user.id,
        district_id=district.id,
        level=level,
        channel="email",
        status=status,
        provider_message_id=msg_id,
        error=last_error,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def dispatch_alerts_for_district(
    db: Session,
    district: District,
    level: str,
    probability: float,
    provider: EmailProvider | None = None,
) -> int:
    """Evaluate and send alerts to all eligible users subscribed to a district."""
    locations = db.query(Location).filter(Location.district_id == district.id).all()
    seen_users: set[int] = set()
    sent_count = 0
    for loc in locations:
        user = loc.user
        if user.id in seen_users:
            continue
        seen_users.add(user.id)
        if should_send_alert(db, user, district, level, probability):
            log = send_alert_to_user(db, user, district, level, probability, provider=provider)
            if log.status == "sent":
                sent_count += 1
    return sent_count
