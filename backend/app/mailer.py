"""Email through Brevo's web API (Render's free plan blocks normal SMTP email)."""
import logging
from html import escape

import httpx

from .config import get_settings

log = logging.getLogger(__name__)


def email_ready() -> bool:
    s = get_settings()
    return bool(s.brevo_api_key and s.email_from)


def send_email(to: str, name: str, subject: str, body: str, link: str) -> bool:
    if not email_ready():
        return False
    s = get_settings()
    html = (f"<p>Hi {escape(name)},</p><p>{escape(body)}</p><p><a href=\"{escape(link)}\">See it on SmartPurchase</a></p>"
            f"<p style=\"color:#667\">You can turn these emails off in your SmartPurchase settings.</p>")
    try:
        response = httpx.post("https://api.brevo.com/v3/smtp/email", headers={"api-key": s.brevo_api_key}, timeout=15,
                              json={"sender": {"email": s.email_from, "name": "SmartPurchase"},
                                    "to": [{"email": to, "name": name}], "subject": subject, "htmlContent": html})
        response.raise_for_status()
        return True
    except httpx.HTTPError as error:
        log.warning("Email not sent: %s", error)
        return False
