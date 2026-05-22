"""SMTP email delivery (Mailtrap-compatible) with a console fallback for local dev."""

from __future__ import annotations

import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

from shared.email_templates import render_invitation_email

logger = logging.getLogger(__name__)


def _smtp_enabled() -> bool:
    return bool(os.getenv("SMTP_HOST"))


def _from_address() -> str:
    email = os.getenv("SMTP_FROM", "noreply@dermacare.app")
    name = os.getenv("SMTP_FROM_NAME", "DermaCare")
    return formataddr((name, email))


def send_email(
    *,
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
) -> None:
    """Send an email via SMTP when configured; otherwise log to stdout."""
    if not _smtp_enabled():
        logger.info(
            "[EMAIL:dev] to=%s subject=%s\n%s",
            to_email,
            subject,
            text_body,
        )
        if html_body:
            logger.debug("[EMAIL:dev] html body length=%s", len(html_body))
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = _from_address()
    message["To"] = to_email
    message.attach(MIMEText(text_body, "plain", "utf-8"))
    if html_body:
        message.attach(MIMEText(html_body, "html", "utf-8"))

    host = os.getenv("SMTP_HOST", "")
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in {"1", "true", "yes"}
    use_ssl = os.getenv("SMTP_USE_SSL", "false").lower() in {"1", "true", "yes"}

    try:
        if use_ssl:
            smtp: smtplib.SMTP = smtplib.SMTP_SSL(host, port, timeout=30)
        else:
            smtp = smtplib.SMTP(host, port, timeout=30)
            smtp.ehlo()
            if use_tls:
                smtp.starttls()
                smtp.ehlo()
        if username and password:
            smtp.login(username, password)
        smtp.send_message(message)
        smtp.quit()
    except smtplib.SMTPException as exc:
        logger.exception("[EMAIL] SMTP failed for %s via %s:%s", to_email, host, port)
        raise RuntimeError(f"SMTP delivery failed: {exc}") from exc

    logger.info("[EMAIL] Sent '%s' to %s via %s:%s", subject, to_email, host, port)


def build_invitation_email(
    *,
    recipient_email: str,
    role: str,
    activation_url: str,
    expires_hours: int,
    clinic_name: str | None,
) -> tuple[str, str, str]:
    from shared.invitations import normalize_invitation_role, role_display_name

    return render_invitation_email(
        recipient_email=recipient_email,
        role_label=role_display_name(normalize_invitation_role(role)),
        activation_url=activation_url,
        expires_hours=expires_hours,
        clinic_name=clinic_name,
    )


def send_invitation_email(
    *,
    recipient_email: str,
    role: str,
    activation_url: str,
    expires_hours: int,
    clinic_name: str | None = None,
) -> None:
    subject, text_body, html_body = build_invitation_email(
        recipient_email=recipient_email,
        role=role,
        activation_url=activation_url,
        expires_hours=expires_hours,
        clinic_name=clinic_name,
    )
    send_email(
        to_email=recipient_email,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
    )
