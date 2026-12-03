"""Check Gmail SMTP credentials locally: python scripts/smtp_check.py

Prompts for the address and app password (never stored) and sends one test email to yourself.
"""

import getpass
import smtplib
from email.mime.text import MIMEText

user = input("Gmail address: ").strip()
password = getpass.getpass("App password (hidden): ").replace(" ", "").strip()
print(f"Password length after removing spaces: {len(password)} (should be 16)")

msg = MIMEText("FloodWatch SMTP test: if you can read this, the credentials work.")
msg["Subject"] = "FloodWatch SMTP test"
msg["From"] = user
msg["To"] = user
try:
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
        s.login(user, password)
        s.sendmail(user, [user], msg.as_string())
    print("SUCCESS: test email sent. Check your inbox.")
except smtplib.SMTPAuthenticationError as e:
    print("LOGIN REJECTED by Gmail:", e.smtp_code, e.smtp_error.decode(errors="ignore"))
except Exception as e:
    print("FAILED:", type(e).__name__, e)
