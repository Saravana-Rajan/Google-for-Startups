"""Offer Generator agent - drafts, renders, stores, and dispatches an offer letter.

After a candidate clears all 5 hiring rounds the coordinator hands this
agent an :class:`OfferContext`. The agent then:

  1. Drafts the personalised prose via :data:`offer_drafter_agent` (an
     ADK :class:`LlmAgent` with :class:`OfferProse` as its output schema).
  2. Composes a deterministic :class:`OfferLetter` record around the
     prose plus the agreed numbers.
  3. Renders a polished A4 PDF via
     :func:`agents.offer_generator.pdf_generator.generate_offer_pdf`.
  4. Uploads the PDF to Cloud Storage via
     :func:`agents.offer_generator.storage_client.upload_pdf_to_gcs`
     (or the local fallback when GCS is unavailable).
  5. Requests a single-signer DocuSign envelope via
     :func:`agents.offer_generator.docusign_client.request_esign` (or
     stub mode when ``DOCUSIGN_API_KEY`` is empty).
  6. Triggers the auto-notifier with ``decision='offer_released'`` so
     the candidate gets a celebratory email with the e-sign link.

Public surface:
  * :data:`offer_drafter_agent` - the ADK ``LlmAgent``.
  * :func:`generate_offer`      - end-to-end helper used by the coordinator.
  * :func:`draft_offer_prose`   - prose-only helper, exported for tests.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from datetime import datetime, timezone

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from .docusign_client import request_esign
from .pdf_generator import generate_offer_pdf
from .prompts import OFFER_DRAFTER_SYSTEM_PROMPT
from .schemas import OfferContext, OfferLetter, OfferProse
from .storage_client import upload_pdf_to_gcs

logger = logging.getLogger(__name__)

_MODEL = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")
_APP_NAME = "aanya-offer-generator"
_USER_ID = "aanya-system"


# ---------------------------------------------------------------------------
# ADK agent definition (leaf)
# ---------------------------------------------------------------------------

offer_drafter_agent: LlmAgent = LlmAgent(
    name="offer_drafter_agent",
    model=_MODEL,
    instruction=OFFER_DRAFTER_SYSTEM_PROMPT,
    output_schema=OfferProse,
    description=(
        "Drafts the personalised prose blocks (title, opening, closing, "
        "signature) for a HireJays offer letter, based on an OfferContext."
    ),
    # output_schema disables LLM-controlled transfer; pin both flags so the
    # agent runs in SingleFlow and never tries to delegate.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _new_offer_id() -> str:
    """Return a fresh prefixed identifier for an offer record."""
    return f"offer-{uuid.uuid4()}"


def _compose_prose(prose: OfferProse) -> str:
    """Stitch the four prose blocks into a single markdown-flavoured string.

    The PDF renderer splits this on blank lines into paragraphs, so we
    use double-newline separators between blocks. The closing paragraph
    is guaranteed to end with the standard 'Looking forward' line by the
    drafter prompt; we still defensively append it if the LLM dropped it.

    Args:
        prose: The four-slot :class:`OfferProse` from the LLM drafter.

    Returns:
        A single string ready to feed into the PDF renderer.
    """
    closing = prose.closing.strip()
    if "Looking forward to having you on the team" not in closing:
        closing = closing.rstrip(".") + ". Looking forward to having you on the team."
    return "\n\n".join(
        [
            prose.opening.strip(),
            closing,
            prose.signature_block.strip(),
        ]
    )


async def draft_offer_prose(context: OfferContext) -> OfferProse:
    """Run the LLM drafter and parse its structured output.

    Args:
        context: The offer context to personalise the prose against.

    Returns:
        A validated :class:`OfferProse`.

    Raises:
        RuntimeError: If the agent does not produce a final response, or
            if the response cannot be parsed as :class:`OfferProse`.
    """
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=_APP_NAME,
        user_id=_USER_ID,
    )
    runner = Runner(
        app_name=_APP_NAME,
        agent=offer_drafter_agent,
        session_service=session_service,
    )

    user_text = (
        "OfferContext (JSON):\n"
        + json.dumps(context.model_dump(mode="json"), indent=2, default=str)
        + "\n\nReturn a single OfferProse JSON object."
    )
    user_message = types.Content(role="user", parts=[types.Part(text=user_text)])

    final_text: str | None = None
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

    if not final_text:
        raise RuntimeError("offer_drafter_agent produced no final text response.")

    try:
        return OfferProse.model_validate_json(final_text)
    except Exception as exc:  # pragma: no cover - defensive parse path
        raise RuntimeError(
            f"Failed to parse OfferProse from model output: {exc!r}\n"
            f"Raw output: {final_text[:1000]}"
        ) from exc


# ---------------------------------------------------------------------------
# Notifier integration
# ---------------------------------------------------------------------------


async def _notify_candidate(context: OfferContext, letter: OfferLetter) -> None:
    """Trigger the auto-notifier with ``decision='offer_released'``.

    Imported lazily so test runs that mock the auto-notifier (or run
    without its templates installed) do not break at import time.

    Args:
        context: The originating offer context (for candidate / job
            display fields).
        letter: The fully composed offer letter (provides the e-sign
            URL surfaced as ``next_round_url`` in the email).
    """
    try:
        from agents.auto_notifier import NotificationContext, notify
    except Exception as exc:  # pragma: no cover - optional dep at runtime
        logger.warning(
            "[offer_generator] could not import auto_notifier (%r); "
            "skipping email notification.",
            exc,
        )
        return

    notification_context = NotificationContext(
        candidate_id=context.candidate_id,
        candidate_name=context.candidate_name,
        candidate_email=context.candidate_email,
        job_id=context.job_id,
        job_title=context.job_title,
        company_name=context.company_name,
        decision="offer_released",
        next_round_url=letter.esign_url,
        extra_context={
            "offer_lpa": f"{letter.base_salary_lpa:.2f}",
            "joining_bonus_inr": f"{int(round(letter.joining_bonus_lpa * 100_000)):,}",
            "location": context.location,
            "joining_date": context.joining_date.strftime("%d %B %Y"),
        },
    )
    try:
        await notify(notification_context, send=True, personalize=False)
    except Exception as exc:  # pragma: no cover - notifier failure path
        logger.warning(
            "[offer_generator] auto_notifier.notify() failed (%r); "
            "offer was still generated (id=%s).",
            exc,
            letter.id,
        )


# ---------------------------------------------------------------------------
# Public end-to-end helper
# ---------------------------------------------------------------------------


async def generate_offer(
    context: OfferContext,
    notify_candidate: bool = True,
) -> OfferLetter:
    """Generate one offer letter end-to-end.

    Pipeline:
      1. Draft the personalised prose via the LLM drafter.
      2. Compose an :class:`OfferLetter` skeleton.
      3. Render the PDF via reportlab.
      4. Upload the PDF to GCS (or local fallback).
      5. Request an e-signature URL via DocuSign (or stub mode).
      6. Optionally trigger the auto-notifier with the e-sign link.

    Args:
        context: The offer context produced by the HR negotiator after
            the agreed compensation is locked.
        notify_candidate: When True (default) the auto-notifier is
            triggered with ``decision='offer_released'``. Set to False
            from tests or when the caller wants to inspect the
            :class:`OfferLetter` before mailing it.

    Returns:
        The fully populated :class:`OfferLetter` record.
    """
    prose = await draft_offer_prose(context)

    # Pre-build a stub letter so the PDF can render with the right prose
    # before we know the storage / esign URLs. We then rebuild with the
    # real URLs once those calls return.
    offer_id = _new_offer_id()
    now = datetime.now(timezone.utc)
    pre_letter = OfferLetter(
        id=offer_id,
        application_id=context.application_id,
        candidate_id=context.candidate_id,
        job_id=context.job_id,
        base_salary_lpa=context.base_salary_lpa,
        joining_bonus_lpa=context.joining_bonus_lpa,
        equity_units=context.equity_units,
        joining_date=context.joining_date,
        expiry_date=context.expiry_date,
        pdf_url="pending://",
        esign_url=None,
        personalized_prose=_compose_prose(prose),
        status="draft",
        sent_at=None,
        accepted_at=None,
        created_at=now,
    )

    pdf_bytes = generate_offer_pdf(pre_letter, context)

    object_path = f"offers/{context.candidate_id}/{offer_id}.pdf"
    pdf_url = await upload_pdf_to_gcs(pdf_bytes, object_path)

    esign_url = await request_esign(
        pdf_bytes=pdf_bytes,
        signer_email=context.candidate_email,
        signer_name=context.candidate_name,
    )

    letter = OfferLetter(
        id=offer_id,
        application_id=context.application_id,
        candidate_id=context.candidate_id,
        job_id=context.job_id,
        base_salary_lpa=context.base_salary_lpa,
        joining_bonus_lpa=context.joining_bonus_lpa,
        equity_units=context.equity_units,
        joining_date=context.joining_date,
        expiry_date=context.expiry_date,
        pdf_url=pdf_url,
        esign_url=esign_url,
        personalized_prose=_compose_prose(prose),
        status="sent" if esign_url else "draft",
        sent_at=datetime.now(timezone.utc) if esign_url else None,
        accepted_at=None,
        created_at=now,
    )

    if notify_candidate:
        await _notify_candidate(context, letter)

    return letter
