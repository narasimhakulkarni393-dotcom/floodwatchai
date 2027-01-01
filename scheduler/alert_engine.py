"""Alert engine: hysteresis, cooldown, deduplication, retries, and bilingual emails."""

from __future__ import annotations

import logging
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
    """Evaluate preferences, hysteresis, cooldown, and escalation.

    Every user who has signed in at least once is eligible (no email-verification gate);
    unsubscribe and email_enabled are still honoured.
    """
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

    # Hysteresis: while a High event is winding down, don't re-alert below hysteresis_clear.
    # Only for a day: later Medium risk is a new event and must be sent.
    winding_down = now < last_time + timedelta(hours=24)
    if winding_down and last_sent.level == "High" and probability < settings.hysteresis_clear:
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


def _send_with_retry(
    provider: EmailProvider, user: User, subject: str, html_body: str, text_body: str
) -> tuple[str, str | None, str | None]:
    """Send with exponential backoff. Returns (status, message_id, error)."""
    last_error = None
    for attempt in range(3):
        try:
            msg_id = provider.send(user.email, subject, html_body, text_body)
            # SMTP without credentials is a no-op; don't record it as delivered
            return ("not_configured" if msg_id == "smtp-dev-noop" else "sent"), msg_id, None
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            logging.getLogger("floodwatch.alerts").warning("Email to user %s failed", user.id, exc_info=True)
            if attempt < 2:
                time.sleep(0.5 * (2**attempt))
    return "failed", None, last_error


def _log(db: Session, user: User, district: District, level: str, status: str, msg_id, error) -> AlertLog:
    log = AlertLog(
        user_id=user.id,
        district_id=district.id,
        level=level,
        channel="email",
        status=status,
        provider_message_id=msg_id,
        error=error,
    )
    db.add(log)
    return log


def send_alert_to_user(
    db: Session,
    user: User,
    district: District,
    level: str,
    probability: float,
    provider: EmailProvider | None = None,
    is_test: bool = False,
) -> AlertLog:
    """Send one district's alert email and persist the result in alert_log."""
    provider = provider or get_email_provider()
    subject, html_body, text_body = render_alert_email(user, district, level, probability)
    if is_test:
        subject = f"[TEST] {subject}"
    status, msg_id, error = _send_with_retry(provider, user, subject, html_body, text_body)
    log = _log(db, user, district, level, status, msg_id, error)
    db.commit()
    db.refresh(log)
    return log


def render_digest_email(
    user: User, alerts: list[tuple[District, str, float]]
) -> tuple[str, str, str]:
    """One email listing every alerting district (highest risk first)."""
    if len(alerts) == 1:
        return render_alert_email(user, *alerts[0])
    settings = get_settings()
    kn = user.language == "kn"
    alerts = sorted(alerts, key=lambda a: (LEVEL_RANK.get(a[1], 0), a[2]), reverse=True)
    n_high = sum(1 for a in alerts if a[1] == "High")
    worst = "High" if n_high else "Medium"
    subject = f"⚠ Flood Warning: {worst} risk in {len(alerts)} Karnataka districts"
    colors = {"Low": "#2E7D32", "Medium": "#C77700", "High": "#B3261E"}

    def name(d: District) -> str:
        return f"{d.name_kn} ({d.name_en})" if kn else d.name_en

    rows = "".join(
        f'<tr><td style="padding:6px 8px;border-bottom:1px solid #E6E1D6;">{name(d)}</td>'
        f'<td style="padding:6px 8px;border-bottom:1px solid #E6E1D6;color:{colors.get(lv, "#C77700")};'
        f'font-weight:bold;">{lv} ({int(p * 100)}%)</td></tr>'
        for d, lv, p in alerts
    )
    tips_src = ZONE_SAFETY_TIPS_KN if kn else ZONE_SAFETY_TIPS_EN
    zones = list(dict.fromkeys(d.zone for d, _, _ in alerts))
    tips = [tips_src.get(z, tips_src["south_interior"])[0] for z in zones]
    tips_html = "".join(f"<li>{t}</li>" for t in tips)
    unsub_token = user.preference.unsubscribe_token if user.preference else ""
    base = settings.site_url.rstrip("/")
    unsub_url = f"{base}/api/v1/unsubscribe?token={unsub_token}"
    dash_url = f"{base}/dashboard"
    html_body = f"""
    <html><body style="font-family:Inter,Arial,sans-serif;background:#F7F5F0;color:#1F2328;padding:24px;">
      <div style="max-width:600px;margin:0 auto;background:#FFFFFF;border:1px solid #E6E1D6;padding:24px;">
        <h2 style="color:#1F4D3A;margin-top:0;">FloodWatch Karnataka — Flood Early Warning</h2>
        <p>{len(alerts)} districts are at elevated flood risk ({n_high} High). Window: next 24–48 hours.</p>
        <table style="border-collapse:collapse;width:100%;">{rows}</table>
        <p><strong>Safety actions:</strong></p><ul>{tips_html}</ul>
        <p><strong>Emergency Helplines:</strong> National {settings.helpline_national} | State {settings.helpline_state_disaster} | District Control {settings.helpline_district_control} | NDRF {settings.helpline_ndrf}</p>
        <p><a href="{dash_url}" style="color:#1F4D3A;font-weight:bold;">Open Dashboard</a></p>
        <hr style="border:none;border-top:1px solid #E6E1D6;">
        <p style="font-size:12px;color:#555;">
          AI-based prediction, not an official government warning. Always verify with KSNDMC, KSDMA and IMD Bengaluru.
          <br>Save your district in Settings to get alerts only for it. <a href="{unsub_url}">Unsubscribe</a>
        </p>
      </div>
    </body></html>
    """
    lines = "\n".join(f"- {name(d)}: {lv} ({int(p * 100)}%)" for d, lv, p in alerts)
    text_body = (
        f"FloodWatch Karnataka - {len(alerts)} districts at elevated flood risk\n\n{lines}\n\n"
        f"Helplines: {settings.helpline_national}, {settings.helpline_state_disaster}, "
        f"{settings.helpline_district_control}\nDashboard: {dash_url}\nUnsubscribe: {unsub_url}\n"
    )
    return subject, html_body, text_body


def dispatch_digest(
    db: Session,
    alerts: list[tuple[District, str, float]],
    provider: EmailProvider | None = None,
) -> int:
    """Send each eligible user ONE email covering all their alerting districts.

    Recipients: users with a saved location in an alerting district get those districts;
    users who signed in but saved no location get every alerting district.
    Per-district cooldown/hysteresis still applies. Returns emails sent.
    """
    if not alerts:
        return 0
    provider = provider or get_email_provider()
    by_id = {d.id: (d, lv, p) for d, lv, p in alerts}
    sent = 0
    for user in db.query(User).all():
        mine = {loc.district_id for loc in user.locations}
        candidates = [by_id[i] for i in (mine & by_id.keys())] if mine else list(by_id.values())
        due = [a for a in candidates if should_send_alert(db, user, *a)]
        if not due:
            continue
        subject, html_body, text_body = render_digest_email(user, due)
        status, msg_id, error = _send_with_retry(provider, user, subject, html_body, text_body)
        for d, lv, _ in due:  # one row per district keeps cooldown tracking per district
            _log(db, user, d, lv, status, msg_id, error)
        db.commit()
        sent += status == "sent"
    return sent


def dispatch_alerts_for_district(
    db: Session,
    district: District,
    level: str,
    probability: float,
    provider: EmailProvider | None = None,
) -> int:
    """Single-district dispatch (used by simulate_flood and tests)."""
    return dispatch_digest(db, [(district, level, probability)], provider=provider)
