"""Auto-Notifier agent - composes and sends candidate-facing emails.

After every pipeline stage the coordinator hands this agent a
:class:`NotificationContext`. The agent picks the correct Jinja2
template, renders it, optionally polishes the body via Gemini, and ships
the email through SendGrid (or stub mode in local development).

Two public surfaces:
  * :data:`email_drafter_agent` - an ADK ``LlmAgent`` configured with a
    ``DraftedEmail`` output schema. Used when ``personalize=True``.
  * :func:`notify` - the convenience helper used by the coordinator.
"""

from __future__ import annotations

import json
import logging
import os
import re
from html.parser import HTMLParser
from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from jinja2 import Environment, FileSystemLoader, TemplateNotFound, select_autoescape

from .prompts import EMAIL_DRAFTER_SYSTEM_PROMPT
from .schemas import DraftedEmail, NotificationContext, NotificationResult
from .sendgrid_client import send_email

logger = logging.getLogger(__name__)

_MODEL = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")
_APP_NAME = "aanya-auto-notifier"
_USER_ID = "aanya-system"

_TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

_jinja_env: Environment = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "xml"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


# ---------------------------------------------------------------------------
# ADK agent definition
# ---------------------------------------------------------------------------

email_drafter_agent: LlmAgent = LlmAgent(
    name="email_drafter_agent",
    model=_MODEL,
    instruction=EMAIL_DRAFTER_SYSTEM_PROMPT,
    output_schema=DraftedEmail,
    description=(
        "Drafts warm, India-flavoured candidate-facing emails for every "
        "pipeline stage based on a NotificationContext."
    ),
    # Leaf agent: never delegates.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


# ---------------------------------------------------------------------------
# Template selection
# ---------------------------------------------------------------------------

_ROUND_TO_INDEX: dict[str, int] = {
    "mcq": 1,
    "coding": 2,
    "tech1": 3,
    "tech2": 4,
    "hr": 5,
}


def pick_template(context: NotificationContext) -> str:
    """Pick the Jinja2 template filename for a given context.

    Selection rules:
      * ``decision == 'shortlisted'``  -> ``shortlisted_round_<n>.html``
      * ``decision == 'rejected'``     -> ``rejected_round_<n>.html``
      * ``decision == 'interview_scheduled'`` -> ``interview_scheduled.html``
      * ``decision == 'offer_released'`` -> ``offer_released.html``
      * ``decision == 'joining_confirmed'`` -> ``welcome_day_1.html``

    Args:
        context: The notification context driving template choice.

    Returns:
        The template filename (relative to the ``templates/`` directory).

    Raises:
        ValueError: If the decision/round combination has no template.
    """
    decision = context.decision
    if decision in ("shortlisted", "rejected"):
        if context.round_type is None:
            raise ValueError(
                f"decision={decision!r} requires round_type to be set."
            )
        idx = _ROUND_TO_INDEX[context.round_type]
        return f"{decision}_round_{idx}.html"
    if decision == "interview_scheduled":
        return "interview_scheduled.html"
    if decision == "offer_released":
        return "offer_released.html"
    if decision == "joining_confirmed":
        return "welcome_day_1.html"
    raise ValueError(f"Unsupported decision={decision!r} for template selection.")


# ---------------------------------------------------------------------------
# HTML -> plaintext fallback
# ---------------------------------------------------------------------------


class _HTMLTextExtractor(HTMLParser):
    """Strip HTML tags into a readable plaintext fallback."""

    _BLOCK_TAGS = {
        "p", "br", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
        "section", "article", "header", "footer", "table",
    }

    def __init__(self) -> None:
        super().__init__()
        self._chunks: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"style", "script", "head"}:
            self._skip += 1
        if tag in self._BLOCK_TAGS:
            self._chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"style", "script", "head"} and self._skip > 0:
            self._skip -= 1
        if tag in self._BLOCK_TAGS:
            self._chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        self._chunks.append(data)

    def get_text(self) -> str:
        raw = "".join(self._chunks)
        # Collapse runs of blank lines and trim trailing whitespace per line.
        lines = [line.strip() for line in raw.splitlines()]
        cleaned: list[str] = []
        prev_blank = False
        for line in lines:
            if not line:
                if not prev_blank:
                    cleaned.append("")
                prev_blank = True
            else:
                cleaned.append(line)
                prev_blank = False
        return re.sub(r"[ \t]+", " ", "\n".join(cleaned)).strip() + "\n"


def html_to_plain(html: str) -> str:
    """Convert HTML to a plaintext fallback suitable for the ``text/plain`` MIME part.

    Uses :class:`html.parser.HTMLParser` (stdlib only) so we have no extra
    runtime dependency. Block-level tags become newlines; ``<style>`` and
    ``<script>`` blocks are dropped entirely.

    Args:
        html: The rendered HTML body.

    Returns:
        A plaintext approximation of the HTML body.
    """
    extractor = _HTMLTextExtractor()
    extractor.feed(html)
    return extractor.get_text()


# ---------------------------------------------------------------------------
# Subject extraction
# ---------------------------------------------------------------------------

_SUBJECT_RE = re.compile(r"<title>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def _extract_subject(rendered_html: str, context: NotificationContext) -> str:
    """Pull the subject out of the rendered ``<title>`` tag.

    The base template renders a ``{% block subject %}`` inside ``<title>``
    so each per-decision template can supply its own subject without
    duplicating the rest of the layout.

    Args:
        rendered_html: The fully rendered HTML body.
        context: Used for a sensible fallback if the title is missing.

    Returns:
        A non-empty subject line.
    """
    match = _SUBJECT_RE.search(rendered_html)
    if match:
        subject = re.sub(r"\s+", " ", match.group(1)).strip()
        if subject:
            return subject
    return f"Update on your application to {context.company_name}"


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render_email(context: NotificationContext) -> DraftedEmail:
    """Render the Jinja2 template chosen for ``context`` into a :class:`DraftedEmail`.

    Args:
        context: The notification context.

    Returns:
        A :class:`DraftedEmail` with HTML body, plaintext fallback,
        subject line, recipient, and decision echo populated.

    Raises:
        ValueError: If no template matches the decision.
        jinja2.TemplateNotFound: If the chosen template file is missing.
    """
    template_name = pick_template(context)
    try:
        template = _jinja_env.get_template(template_name)
    except TemplateNotFound as exc:
        raise TemplateNotFound(
            f"Auto-Notifier template missing: {template_name}"
        ) from exc

    # Use mode='python' so datetime fields stay as datetime objects (the
    # templates call ``.strftime(...)`` on ``next_round_datetime``).
    html_body = template.render(**context.model_dump(mode="python"))
    plain_body = html_to_plain(html_body)
    subject = _extract_subject(html_body, context)

    return DraftedEmail(
        to=context.candidate_email,
        subject=subject,
        html_body=html_body,
        plain_body=plain_body,
        decision=context.decision or "unknown",
    )


# ---------------------------------------------------------------------------
# LLM personalisation (optional)
# ---------------------------------------------------------------------------


async def _personalize_with_llm(
    base_email: DraftedEmail,
    context: NotificationContext,
) -> DraftedEmail:
    """Ask the email drafter agent to polish the rendered email.

    The base render is included in the prompt as a starting point so the
    LLM does not have to reinvent the structure. The agent's structured
    output (a ``DraftedEmail``) is parsed and returned.

    Args:
        base_email: The mechanically rendered email to polish.
        context: Original notification context for grounding.

    Returns:
        A polished :class:`DraftedEmail`. If anything goes wrong the
        original ``base_email`` is returned untouched (logged as a warning).
    """
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=_APP_NAME,
        user_id=_USER_ID,
    )
    runner = Runner(
        app_name=_APP_NAME,
        agent=email_drafter_agent,
        session_service=session_service,
    )

    user_text = (
        "Notification context (JSON):\n"
        + json.dumps(context.model_dump(mode="json"), indent=2, default=str)
        + "\n\nDraft email to polish (HTML body included):\n"
        + json.dumps(base_email.model_dump(mode="json"), indent=2)
        + "\n\nReturn a single DraftedEmail JSON object."
    )
    user_message = types.Content(role="user", parts=[types.Part(text=user_text)])

    final_text: str | None = None
    try:
        async for event in runner.run_async(
            user_id=_USER_ID,
            session_id=session.id,
            new_message=user_message,
        ):
            if event.is_final_response() and event.content and event.content.parts:
                final_text = "".join(
                    part.text
                    for part in event.content.parts
                    if part.text and not getattr(part, "thought", False)
                )
    except Exception as exc:  # pragma: no cover - LLM failure path
        logger.warning("LLM personalisation failed (%r); falling back to template.", exc)
        return base_email

    if not final_text:
        logger.warning("LLM personalisation returned no text; falling back to template.")
        return base_email

    try:
        return DraftedEmail.model_validate_json(final_text)
    except Exception as exc:  # pragma: no cover - parse failure path
        logger.warning(
            "Failed to parse polished DraftedEmail (%r); falling back to template.",
            exc,
        )
        return base_email


# ---------------------------------------------------------------------------
# Public helper used by the coordinator
# ---------------------------------------------------------------------------


async def notify(
    context: NotificationContext,
    send: bool = True,
    personalize: bool = False,
) -> tuple[DraftedEmail, NotificationResult]:
    """Compose and (optionally) send a candidate notification.

    Args:
        context: The pipeline-stage notification context.
        send: When True (default) push the email through SendGrid (or
            stub mode if no API key is configured). When False the email
            is composed but not sent and the returned
            :class:`NotificationResult` reflects ``provider_status="NOT_SENT"``.
        personalize: When True the rendered template is passed through
            the LLM email drafter for one extra polish pass before
            sending. Off by default to keep the path deterministic and
            cheap.

    Returns:
        A 2-tuple of (:class:`DraftedEmail`, :class:`NotificationResult`).
    """
    drafted = render_email(context)

    if personalize:
        drafted = await _personalize_with_llm(drafted, context)

    if not send:
        from datetime import datetime, timezone

        result = NotificationResult(
            sent=False,
            provider_message_id=None,
            provider_status="NOT_SENT",
            sent_at=datetime.now(timezone.utc),
            error_message=None,
        )
        return drafted, result

    result = await send_email(
        to=str(drafted.to),
        subject=drafted.subject,
        html=drafted.html_body,
        plain=drafted.plain_body,
    )
    return drafted, result
