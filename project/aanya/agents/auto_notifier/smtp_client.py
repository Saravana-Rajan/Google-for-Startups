"""Async SMTP wrapper used by the Auto-Notifier agent.

Sends email through any SMTP server using Python's standard-library
``smtplib``. By default we use Gmail SMTP on port 587 with STARTTLS.
The synchronous ``smtplib`` is wrapped in ``asyncio.to_thread`` so the
rest of HireJays (which is async-first thanks to ADK and FastAPI) can call
``send_email`` without blocking the event loop.

When ``SMTP_PASSWORD`` is missing or empty we short-circuit into a stub
that logs the would-be send and returns a successful
:class:`NotificationResult` with ``provider_status='STUB_MODE'``. This
lets local development and CI run end-to-end without provisioning real
credentials.

Required env vars (when not in stub mode):
  * SMTP_HOST     - e.g. ``smtp.gmail.com`` (default)
  * SMTP_PORT     - e.g. ``587`` (default, STARTTLS) or ``465`` (SSL)
  * SMTP_USER     - your full email address (e.g. ``you@gmail.com``)
  * SMTP_PASSWORD - **app password** for Gmail (NOT your account password).
                    Generate at https://myaccount.google.com/apppasswords
                    after enabling 2FA on your Google account.

Optional:
  * SMTP_FROM_EMAIL - sender display address (defaults to SMTP_USER)
  * SMTP_FROM_NAME  - sender display name (default ``HireJays - AI Hiring``)
  * SMTP_USE_SSL    - set to ``true`` to use SMTP_SSL on port 465 instead
                      of STARTTLS on 587.
"""

from __future__ import annotations

import asyncio
import logging
import os
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from .schemas import NotificationResult

logger = logging.getLogger(__name__)

_DEFAULT_FROM_NAME = "HireJays - AI Hiring"


def _stub_result(to: str, subject: str) -> NotificationResult:
    """Build a synthetic success result for stub mode.

    Args:
        to: Destination email address (used only for the log line).
        subject: Subject line (used only for the log line).

    Returns:
        A :class:`NotificationResult` with ``provider_status='STUB_MODE'``.
    """
    logger.info(
        "[auto_notifier:STUB_MODE] would send to=%s subject=%r",
        to,
        subject,
    )
    return NotificationResult(
        sent=True,
        provider_message_id=None,
        provider_status="STUB_MODE",
        sent_at=datetime.now(timezone.utc),
        error_message=None,
    )


def _send_via_smtp_sync(
    *,
    host: str,
    port: int,
    user: str,
    password: str,
    use_ssl: bool,
    to: str,
    subject: str,
    html: str,
    plain: str,
    from_email: str,
    from_name: str,
) -> NotificationResult:
    """Synchronously dispatch one email through SMTP.

    Args:
        host: SMTP server hostname (e.g. ``smtp.gmail.com``).
        port: SMTP server port (587 STARTTLS, 465 SMTPS).
        user: SMTP auth username (usually the full email address).
        password: SMTP auth password (an *app password* for Gmail).
        use_ssl: When ``True`` use ``SMTP_SSL`` on ``port`` (no STARTTLS).
                 When ``False`` open a plain SMTP and upgrade with STARTTLS.
        to: Recipient email address.
        subject: Subject line.
        html: HTML body.
        plain: Plaintext fallback body.
        from_email: Sender address shown to the recipient.
        from_name: Friendly sender display name.

    Returns:
        A :class:`NotificationResult` reflecting the SMTP outcome.
    """
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr((from_name, from_email))
    message["To"] = to
    message_id = make_msgid(domain=from_email.split("@")[-1] if "@" in from_email else "hirejays.ai")
    message["Message-ID"] = message_id
    message.set_content(plain)
    message.add_alternative(html, subtype="html")

    ssl_context = ssl.create_default_context()

    try:
        if use_ssl:
            with smtplib.SMTP_SSL(host, port, context=ssl_context, timeout=30) as server:
                server.login(user, password)
                server.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=30) as server:
                server.ehlo()
                server.starttls(context=ssl_context)
                server.ehlo()
                server.login(user, password)
                server.send_message(message)
    except smtplib.SMTPAuthenticationError as exc:
        return NotificationResult(
            sent=False,
            provider_message_id=message_id,
            provider_status="AUTH_ERROR",
            sent_at=datetime.now(timezone.utc),
            error_message=(
                "SMTP authentication failed. For Gmail, you must use an "
                "app password (not your account password) and have 2FA on. "
                f"Underlying error: {exc!r}"
            ),
        )
    except (smtplib.SMTPException, OSError) as exc:
        return NotificationResult(
            sent=False,
            provider_message_id=message_id,
            provider_status="SMTP_ERROR",
            sent_at=datetime.now(timezone.utc),
            error_message=repr(exc),
        )

    return NotificationResult(
        sent=True,
        provider_message_id=message_id,
        provider_status="250",
        sent_at=datetime.now(timezone.utc),
        error_message=None,
    )


async def send_email(
    to: str,
    subject: str,
    html: str,
    plain: str,
    from_email: str | None = None,
    from_name: str | None = None,
) -> NotificationResult:
    """Send a single email via SMTP (or stub mode).

    Stub mode is triggered when ``SMTP_PASSWORD`` is missing or empty.
    In stub mode no network call is made; the function logs the intended
    send and returns a success result with ``provider_status='STUB_MODE'``.

    Args:
        to: Recipient email address.
        subject: Subject line.
        html: Rendered HTML body.
        plain: Plaintext fallback body.
        from_email: Override sender address. Defaults to ``SMTP_FROM_EMAIL``
                    or ``SMTP_USER`` from env.
        from_name: Override sender display name. Defaults to
                   ``SMTP_FROM_NAME`` or ``"HireJays - AI Hiring"``.

    Returns:
        A :class:`NotificationResult` describing the outcome.
    """
    password = os.getenv("SMTP_PASSWORD", "").strip()
    if not password:
        return _stub_result(to=to, subject=subject)

    host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    port = int(os.getenv("SMTP_PORT", "587").strip() or "587")
    user = os.getenv("SMTP_USER", "").strip()
    if not user:
        logger.error("SMTP_USER not set; cannot authenticate")
        return NotificationResult(
            sent=False,
            provider_message_id=None,
            provider_status="CONFIG_ERROR",
            sent_at=datetime.now(timezone.utc),
            error_message="SMTP_USER env var is empty.",
        )

    use_ssl = os.getenv("SMTP_USE_SSL", "false").strip().lower() in {"1", "true", "yes"}
    resolved_from_email = (from_email or os.getenv("SMTP_FROM_EMAIL", "").strip() or user)
    resolved_from_name = (from_name or os.getenv("SMTP_FROM_NAME", "").strip() or _DEFAULT_FROM_NAME)

    return await asyncio.to_thread(
        _send_via_smtp_sync,
        host=host,
        port=port,
        user=user,
        password=password,
        use_ssl=use_ssl,
        to=to,
        subject=subject,
        html=html,
        plain=plain,
        from_email=resolved_from_email,
        from_name=resolved_from_name,
    )
