"""
Email dispatch service for AutoAssist.
Handles password reset links via SMTP when configured in environment variables,
or provides transparent development fallback with explicit reset links without false claims.
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app

logger = logging.getLogger(__name__)

def send_password_reset_notification(recipient_email: str, recipient_name: str, reset_url: str):
    """
    Sends or provides a password reset link.
    If SMTP server is configured in environment, dispatches actual email.
    If SMTP is not configured, provides a transparent development mechanism
    and explicitly states that SMTP is unconfigured (never falsely claiming email was sent).
    """
    config = current_app.config
    mail_server = config.get("MAIL_SERVER")
    mail_port = config.get("MAIL_PORT", 587)
    mail_username = config.get("MAIL_USERNAME")
    mail_password = config.get("MAIL_PASSWORD")
    mail_use_tls = config.get("MAIL_USE_TLS", True)
    default_sender = config.get("MAIL_DEFAULT_SENDER", "no-reply@autoassist.com")

    # If production SMTP is configured
    if mail_server and mail_username and mail_password:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = "AutoAssist - Password Reset Request"
            msg["From"] = default_sender
            msg["To"] = recipient_email

            text_body = f"""Hello {recipient_name},

You requested a password reset for your AutoAssist account.
Please visit the following link to reset your password (valid for {config.get('RESET_TOKEN_EXPIRATION_MINUTES', 60)} minutes):

{reset_url}

If you did not request this reset, please ignore this email.

Best regards,
The AutoAssist Team
"""
            msg.attach(MIMEText(text_body, "plain"))

            with smtplib.SMTP(mail_server, mail_port, timeout=10) as server:
                if mail_use_tls:
                    server.starttls()
                server.login(mail_username, mail_password)
                server.sendmail(default_sender, [recipient_email], msg.as_string())

            logger.info(f"Password reset email sent via SMTP to {recipient_email}")
            return {
                "sent": True,
                "method": "smtp",
                "message": f"Password reset instructions have been sent to {recipient_email}."
            }
        except Exception as e:
            logger.error(f"Failed to send email via SMTP: {e}")
            return {
                "sent": False,
                "method": "smtp_error",
                "message": f"SMTP delivery failed: {str(e)}",
                "reset_url": reset_url
            }

    # Development fallback (SMTP is not configured in environment)
    logger.info(f"[DEV MODE] SMTP not configured. Password reset link for {recipient_email}: {reset_url}")
    return {
        "sent": False,
        "method": "development",
        "message": (
            "Development Mode Notice: SMTP email server is not configured in your environment. "
            "To complete testing, use the direct reset link provided below."
        ),
        "reset_url": reset_url
    }
