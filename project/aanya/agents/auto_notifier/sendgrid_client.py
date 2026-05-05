"""Async SendGrid wrapper used by the Auto-Notifier agent.

The official ``sendgrid`` SDK is synchronous. We wrap it in
``asyncio.to_thread`` so the rest of Aanya (which is async-first thanks
to ADK and FastAPI) can call ``send_email`` without blocking the event
loop. When the ``SENDGRID_API_KEY`` environment variable is missing or
empty we short-circuit into a stub that logs the would-be send and
returns a successful :class:`NotificationResult` with provider_status
``"STUB_MODE"``. This lets local development and CI run end-to-end
without provisioning real credentials.
"""

from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timezone

from .schemas import NotificationResult

logger = logging.getLogger(__name__)

_DEFAULT_FROM_EMAIL = "noreply@aanya.ai"
_DEFAULT_FROM_NAME = "Aanya - AI Hiring"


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


def _send_via_sendgrid_sync(
    *,
    api_key: str,
    to: str,
    subject: str,
    html: str,
    plain: str,
    from_email: str,
    from_name: str,
) -> NotificationResult:
    """Synchronously dispatch one email through the SendGrid v3 API.

    Imported lazily so the module is importable without the ``sendgrid``
    package being present (e.g. unit tests that exercise stub mode only).

    Args:
        api_key: A valid SendGrid API key.
        to: Recipient email address.
        subject: Subject line.
        html: HTML body.
        plain: Plaintext fallback body.
        from_email: Verified sender address.
        from_name: Friendly sender display name.

    Returns:
        A :class:`NotificationResult` reflecting the SendGrid response.
    """
    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Content, Email, Mail, To
    except ImportError as exc:  # pragma: no cover - env-dependent path
        return NotificationResult(
            sent=False,
            provider_message_id=None,
            provider_status="IMPORT_ERROR",
            sent_at=datetime.now(timezone.utc),
            error_message=f"sendgrid package not installed: {exc!r}",
        )

    message = Mail(
        from_email=Email(from_email, from_name),
        to_emails=To(to),
        subject=subject,
        plain_text_content=Content("text/plain", plain),
        html_content=Content("text/html", html),
    )

    try:
        client = SendGridAPIClient(api_key=api_key)
        response = client.send(message)
    except Exception as exc:  # pragma: no cover - network error path
        return NotificationResult(
            sent=False,
            provider_message_id=None,
            provider_status="EXCEPTION",
            sent_at=datetime.now(timezone.utc),
            error_message=repr(exc),
        )

    status_code = getattr(response, "status_code", 0)
    headers = getattr(response, "headers", {}) or {}
    # SendGrid returns the message id under "X-Message-Id".
    message_id = None
    try:
        message_id = headers.get("X-Message-Id") if hasattr(headers, "get") else None
    except Exception:  # pragma: no cover - defensive
        message_id = None

    sent_ok = 200 <= int(status_code) < 300
    return NotificationResult(
        sent=sent_ok,
        provider_message_id=message_id,
        provider_status=f"{status_code}",
        sent_at=datetime.now(timezone.utc),
        error_message=None if sent_ok else f"SendGrid returned {status_code}",
    )


async def send_email(
    to: str,
    subject: str,
    html: str,
    plain: str,
    from_email: str = _DEFAULT_FROM_EMAIL,
    from_name: str = _DEFAULT_FROM_NAME,
) -> NotificationResult:
    """Send a single email through SendGrid (or stub mode).

    Stub mode is triggered when ``SENDGRID_API_KEY`` is missing or empty.
    In stub mode no network call is made; the function logs the intended
    send and returns a success result with ``provider_status='STUB_MODE'``.

    Args:
        to: Recipient email address.
        subject: Subject line.
        html: Rendered HTML body.
        plain: Plaintext fallback body.
        from_email: Verified sender address (default: noreply@aanya.ai).
        from_name: Friendly display name for the sender.

    Returns:
        A :class:`NotificationResult` describing the outcome.
    """
    api_key = os.getenv("SENDGRID_API_KEY", "").strip()
    if not api_key:
        return _stub_result(to=to, subject=subject)

    return await asyncio.to_thread(
        _send_via_sendgrid_sync,
        api_key=api_key,
        to=to,
        subject=subject,
        html=html,
        plain=plain,
        from_email=from_email,
        from_name=from_name,
    )
