"""Email provider interface with SendGrid, Amazon SES, and Gmail SMTP implementations."""

from __future__ import annotations

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Protocol

from backend.config import get_settings


class EmailProvider(Protocol):
    def send(self, to_email: str, subject: str, html_body: str, text_body: str) -> str:
        """Send an email and return a provider message ID."""
        ...


class SMTPProvider:
    def send(self, to_email: str, subject: str, html_body: str, text_body: str) -> str:
        settings = get_settings()
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{settings.email_from_name} <{settings.email_from}>"
        msg["To"] = to_email
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        if not settings.smtp_user or not settings.smtp_password:
            return "smtp-dev-noop"

        if settings.smtp_port == 465:  # implicit TLS (STARTTLS on 587 is dropped on some hosts)
            ctx = smtplib.SMTP_SSL(settings.smtp_host, 465, timeout=15)
        else:
            ctx = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15)
        with ctx as server:
            if settings.smtp_port != 465:
                server.starttls()
            # app passwords are shown as "abcd efgh ..."; CLI-entered values may carry CR/LF
            server.login(settings.smtp_user.strip(), settings.smtp_password.replace(" ", "").strip())
            server.sendmail(settings.email_from.strip(), [to_email], msg.as_string())
        return "smtp-sent"


class SendGridProvider:
    def send(self, to_email: str, subject: str, html_body: str, text_body: str) -> str:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail

        settings = get_settings()
        message = Mail(
            from_email=(settings.email_from, settings.email_from_name),
            to_emails=to_email,
            subject=subject,
            plain_text_content=text_body,
            html_content=html_body,
        )
        sg = SendGridAPIClient(settings.sendgrid_api_key)
        resp = sg.send(message)
        return resp.headers.get("X-Message-Id", f"sg-{resp.status_code}")


class SESProvider:
    def send(self, to_email: str, subject: str, html_body: str, text_body: str) -> str:
        import boto3

        settings = get_settings()
        client = boto3.client("ses", region_name=settings.aws_region)
        resp = client.send_email(
            Source=f"{settings.email_from_name} <{settings.email_from}>",
            Destination={"ToAddresses": [to_email]},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {
                    "Text": {"Data": text_body, "Charset": "UTF-8"},
                    "Html": {"Data": html_body, "Charset": "UTF-8"},
                },
            },
        )
        return resp["MessageId"]


def get_email_provider() -> EmailProvider:
    provider = get_settings().email_provider.lower()
    if provider == "sendgrid":
        return SendGridProvider()
    if provider == "ses":
        return SESProvider()
    return SMTPProvider()
