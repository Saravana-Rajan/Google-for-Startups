"""Auto-Notifier agent package.

After every pipeline stage (MCQ -> coding -> tech1 -> tech2 -> HR ->
offer -> Day 1) HireJays' coordinator hands this agent a
:class:`NotificationContext`. The agent picks the matching Jinja2
template, optionally polishes it via Gemini, and sends the email through
SMTP (Gmail by default, or stub mode in local dev).

Public surface:
  * :data:`email_drafter_agent` - the ADK ``LlmAgent``.
  * :func:`notify`              - compose-and-send convenience helper.
  * :func:`render_email`        - template-only renderer (no send).
  * :func:`pick_template`       - decision/round -> template filename.
  * :func:`html_to_plain`       - HTML -> plaintext fallback util.
  * :func:`send_email`          - low-level SMTP wrapper (Gmail-friendly).
  * Schemas: :class:`NotificationContext`, :class:`DraftedEmail`,
    :class:`NotificationResult`.
"""

from .agent import (
    email_drafter_agent,
    html_to_plain,
    notify,
    pick_template,
    render_email,
)
from .prompts import EMAIL_DRAFTER_SYSTEM_PROMPT
from .schemas import DraftedEmail, NotificationContext, NotificationResult
from .smtp_client import send_email

__all__ = [
    "EMAIL_DRAFTER_SYSTEM_PROMPT",
    "DraftedEmail",
    "NotificationContext",
    "NotificationResult",
    "email_drafter_agent",
    "html_to_plain",
    "notify",
    "pick_template",
    "render_email",
    "send_email",
]
