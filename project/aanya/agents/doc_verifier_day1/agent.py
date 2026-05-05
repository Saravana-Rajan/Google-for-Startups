"""Document Verifier + Day-1 Briefer agent (HireJays agent #15).

This module exposes four ADK :class:`LlmAgent` instances and three async
helpers:

  * :data:`aadhar_verifier_agent`        - inspects Aadhar card images.
  * :data:`pan_verifier_agent`           - inspects PAN card images.
  * :data:`bank_passbook_verifier_agent` - inspects bank passbook /
    cancelled cheque images.
  * :data:`day1_briefer_agent`           - composes the Day-1 welcome email.
  * :func:`verify_document`              - routes a single submission to
    the right verifier agent.
  * :func:`verify_all_required`          - verifies the whole document
    bundle in parallel and returns an aggregate result.
  * :func:`generate_day1_briefing`       - composes (and optionally
    sends) the Day-1 welcome briefing.

Every Gemini call uses the multimodal pattern from
:mod:`agents.resume_scorer.agent`: an ``inline_data`` part for the file
plus a small text part for instructions.

Vertex AI is configured via process-level environment variables (the
hackathon rules require the Vertex AI client, not AI Studio):

  * ``GOOGLE_GENAI_USE_VERTEXAI=true``
  * ``GOOGLE_CLOUD_PROJECT=gemini-enterprise-475109``
  * ``GOOGLE_CLOUD_LOCATION=us-central1``
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from .prompts import (
    AADHAR_VERIFIER_SYSTEM_PROMPT,
    BANK_PASSBOOK_VERIFIER_SYSTEM_PROMPT,
    DAY1_BRIEFER_SYSTEM_PROMPT,
    PAN_VERIFIER_SYSTEM_PROMPT,
)
from .schemas import (
    Day1Briefing,
    Day1BriefingContext,
    DocType,
    DocumentSubmission,
    DocumentVerification,
    DocumentVerificationResult,
)

logger = logging.getLogger(__name__)

_APP_NAME = "aanya-doc-verifier-day1"
_USER_ID = "aanya-system"
_MODEL = "gemini-2.5-flash"

# Required Indian KYC bundle. ``bank_passbook`` and ``cancelled_cheque``
# are interchangeable (either one satisfies the bank-document slot).
_REQUIRED_TYPES: tuple[DocType, ...] = ("aadhar", "pan", "bank_passbook")
_BANK_DOC_ALIASES: frozenset[DocType] = frozenset({"bank_passbook", "cancelled_cheque"})


# ---------------------------------------------------------------------------
# ADK agent definitions
# ---------------------------------------------------------------------------

aadhar_verifier_agent: LlmAgent = LlmAgent(
    name="aadhar_verifier_agent",
    model=_MODEL,
    instruction=AADHAR_VERIFIER_SYSTEM_PROMPT,
    output_schema=DocumentVerification,
    description=(
        "Inspects an Aadhar card image via Gemini multimodal and emits a "
        "structured DocumentVerification."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

pan_verifier_agent: LlmAgent = LlmAgent(
    name="pan_verifier_agent",
    model=_MODEL,
    instruction=PAN_VERIFIER_SYSTEM_PROMPT,
    output_schema=DocumentVerification,
    description=(
        "Inspects an Indian PAN card image via Gemini multimodal and emits "
        "a structured DocumentVerification."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

bank_passbook_verifier_agent: LlmAgent = LlmAgent(
    name="bank_passbook_verifier_agent",
    model=_MODEL,
    instruction=BANK_PASSBOOK_VERIFIER_SYSTEM_PROMPT,
    output_schema=DocumentVerification,
    description=(
        "Inspects a bank passbook or cancelled cheque image via Gemini "
        "multimodal and emits a structured DocumentVerification."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

day1_briefer_agent: LlmAgent = LlmAgent(
    name="day1_briefer_agent",
    model=_MODEL,
    instruction=DAY1_BRIEFER_SYSTEM_PROMPT,
    output_schema=Day1Briefing,
    description=(
        "Composes a personalised, India-appropriate Day-1 welcome email "
        "from a Day1BriefingContext."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


# Routing table: document type -> verifier agent.
_VERIFIER_BY_TYPE: dict[DocType, LlmAgent] = {
    "aadhar": aadhar_verifier_agent,
    "pan": pan_verifier_agent,
    "bank_passbook": bank_passbook_verifier_agent,
    "cancelled_cheque": bank_passbook_verifier_agent,
}


# ---------------------------------------------------------------------------
# Multimodal user-message builders
# ---------------------------------------------------------------------------


def _build_verifier_message(submission: DocumentSubmission) -> types.Content:
    """Construct the multimodal user turn for a document verifier.

    The submission's raw bytes are attached as an ``inline_data`` part and
    the candidate id is sent as a separate text part so the model can
    echo it back into the structured output.

    Args:
        submission: The candidate-uploaded document.

    Returns:
        A ``types.Content`` user message ready to feed to the verifier
        agent.
    """
    return types.Content(
        role="user",
        parts=[
            types.Part(
                inline_data=types.Blob(
                    mime_type=submission.mime_type,
                    data=submission.file_bytes,
                ),
            ),
            types.Part(
                text=(
                    f"candidate_id: {submission.candidate_id}\n"
                    f"declared_type: {submission.type}\n"
                    f"file_name: {submission.file_name}\n\n"
                    "Inspect the attached document and return a single "
                    "DocumentVerification JSON object."
                ),
            ),
        ],
    )


def _build_briefer_message(context: Day1BriefingContext) -> types.Content:
    """Construct the user turn for the Day-1 briefer agent.

    Args:
        context: The Day-1 briefing context.

    Returns:
        A ``types.Content`` user message containing the context as
        JSON.
    """
    return types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Day1BriefingContext (JSON):\n"
                    + json.dumps(context.model_dump(mode="json"), indent=2, default=str)
                    + "\n\nCompose the Day-1 welcome briefing and return a "
                    "single Day1Briefing JSON object."
                ),
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Runner driver
# ---------------------------------------------------------------------------


async def _run_agent_to_json(agent: LlmAgent, user_message: types.Content) -> str:
    """Drive ``agent`` with ``user_message`` and return the final JSON text.

    Spins up an in-memory ADK ``Runner`` per call so verifications run in
    isolation - safe for parallel ``asyncio.gather`` use.

    Args:
        agent: The ADK ``LlmAgent`` to invoke.
        user_message: The multimodal user turn.

    Returns:
        The agent's final response text (expected to be a JSON object
        matching the agent's ``output_schema``).

    Raises:
        RuntimeError: If the agent produces no final text response.
    """
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=_APP_NAME,
        user_id=_USER_ID,
    )
    runner = Runner(
        app_name=_APP_NAME,
        agent=agent,
        session_service=session_service,
    )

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
        raise RuntimeError(
            f"{agent.name} produced no final text response."
        )
    return final_text


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------


async def verify_document(submission: DocumentSubmission) -> DocumentVerification:
    """Verify a single candidate document via the appropriate Gemini agent.

    Routes the submission to the verifier registered for its
    ``type``. Photo, education-certificate, and experience-letter
    submissions are accepted but pass through a stub verifier (they are
    not part of the required KYC bundle).

    Args:
        submission: The document to verify.

    Returns:
        A typed :class:`DocumentVerification` whose ``candidate_id`` and
        ``type`` echo the submission.

    Raises:
        RuntimeError: If the underlying agent produces unparseable
            output.
    """
    verifier = _VERIFIER_BY_TYPE.get(submission.type)
    if verifier is None:
        # Optional doc types (photo, education_cert, experience_letter)
        # are accepted without an LLM verification pass.
        return DocumentVerification(
            candidate_id=submission.candidate_id,
            type=submission.type,
            verified=True,
            confidence=1.0,
            extracted_fields={"file_name": submission.file_name},
            warnings=[
                "Optional document type accepted without LLM verification."
            ],
            rejection_reason=None,
            verified_at=datetime.now(timezone.utc),
        )

    user_message = _build_verifier_message(submission)
    final_text = await _run_agent_to_json(verifier, user_message)

    try:
        result = DocumentVerification.model_validate_json(final_text)
    except Exception as exc:  # pragma: no cover - defensive parse path
        raise RuntimeError(
            f"Failed to parse DocumentVerification from {verifier.name} "
            f"output: {exc!r}\nRaw output: {final_text[:1000]}"
        ) from exc

    # Force-echo candidate_id and type so a model that drops/changes them
    # does not corrupt downstream aggregation.
    return result.model_copy(
        update={"candidate_id": submission.candidate_id, "type": submission.type}
    )


async def verify_all_required(
    submissions: list[DocumentSubmission],
) -> DocumentVerificationResult:
    """Verify a candidate's whole document bundle in parallel.

    Each submission is sent to its matching verifier concurrently via
    :func:`asyncio.gather`. The aggregate result reports whether all
    required documents (Aadhar + PAN + bank document) were both
    submitted and verified.

    Status semantics:
      * ``all_verified``  - every required document is present AND
        every required document verified cleanly.
      * ``some_failed``   - every required document is present, but at
        least one failed verification.
      * ``missing_docs``  - at least one required document type is not
        in the submission set at all (regardless of whether the docs
        that ARE present verified).

    Args:
        submissions: The candidate's uploaded documents. Must be
            non-empty and must all share the same ``candidate_id``.

    Returns:
        An aggregate :class:`DocumentVerificationResult`.

    Raises:
        ValueError: If ``submissions`` is empty or mixes candidate ids.
    """
    if not submissions:
        raise ValueError("verify_all_required requires at least one submission.")
    candidate_ids = {s.candidate_id for s in submissions}
    if len(candidate_ids) != 1:
        raise ValueError(
            f"All submissions must share one candidate_id; got {sorted(candidate_ids)}."
        )
    candidate_id = candidate_ids.pop()

    verifications = await asyncio.gather(
        *(verify_document(s) for s in submissions)
    )

    # Required-type presence: bank_passbook is satisfied by either a
    # bank_passbook OR a cancelled_cheque submission.
    submitted_types: set[DocType] = {s.type for s in submissions}
    missing: list[DocType] = []
    for required in _REQUIRED_TYPES:
        if required == "bank_passbook":
            if not (submitted_types & _BANK_DOC_ALIASES):
                missing.append(required)
        elif required not in submitted_types:
            missing.append(required)

    all_required_present = not missing

    overall_status: str
    if missing:
        overall_status = "missing_docs"
    else:
        # Every required doc is present - now check verification verdicts
        # on the documents that fill the required slots.
        required_verified = True
        for v in verifications:
            if v.type in _REQUIRED_TYPES or v.type in _BANK_DOC_ALIASES:
                if not v.verified:
                    required_verified = False
                    break
        overall_status = "all_verified" if required_verified else "some_failed"

    return DocumentVerificationResult(
        candidate_id=candidate_id,
        submissions_processed=len(submissions),
        verifications=list(verifications),
        all_required_present=all_required_present,
        missing_required=missing,
        overall_status=overall_status,  # type: ignore[arg-type]
    )


async def generate_day1_briefing(
    context: Day1BriefingContext,
    send_email: bool = True,
) -> Day1Briefing:
    """Compose (and optionally dispatch) a Day-1 welcome briefing.

    The briefer agent generates the personalised email body. When
    ``send_email`` is True, the email is then dispatched via
    :func:`agents.auto_notifier.notify` with
    ``decision="joining_confirmed"`` (which routes through the existing
    ``welcome_day_1.html`` template path).

    Args:
        context: The structured Day-1 context.
        send_email: When True (default), dispatch the email and stamp
            ``sent`` / ``sent_at`` on the returned briefing.

    Returns:
        A :class:`Day1Briefing` with the composed bodies and (when
        ``send_email=True`` and dispatch succeeded) ``sent=True`` plus a
        ``sent_at`` timestamp.

    Raises:
        RuntimeError: If the briefer agent produces unparseable output.
    """
    user_message = _build_briefer_message(context)
    final_text = await _run_agent_to_json(day1_briefer_agent, user_message)

    try:
        briefing = Day1Briefing.model_validate_json(final_text)
    except Exception as exc:  # pragma: no cover - defensive parse path
        raise RuntimeError(
            f"Failed to parse Day1Briefing from day1_briefer_agent output: "
            f"{exc!r}\nRaw output: {final_text[:1000]}"
        ) from exc

    # Force-echo identity fields so a stray model edit cannot drift them.
    briefing = briefing.model_copy(
        update={"candidate_id": context.candidate_id, "context": context}
    )

    if not send_email:
        return briefing.model_copy(update={"sent": False, "sent_at": None})

    try:
        # Imported lazily so unit tests can mock the auto_notifier surface
        # without paying its import cost up front.
        from agents.auto_notifier import NotificationContext, notify

        notif_context = NotificationContext(
            candidate_id=context.candidate_id,
            candidate_name=context.candidate_name,
            candidate_email=context.candidate_email,
            job_id=f"job-{context.candidate_id}",
            job_title=context.role_title,
            company_name=context.company_name,
            decision="joining_confirmed",
            extra_context={
                "reporting_time": context.reporting_time,
                "office_address": context.office_address,
                "hr_buddy": f"{context.buddy_name} ({context.buddy_email})",
                "joining_date": context.joining_date.isoformat(),
                "dress_code": context.dress_code,
                "schedule_blocks": context.schedule_blocks,
                "things_to_bring": context.things_to_bring,
                "parking_info": context.parking_info,
                "contact_for_help": context.contact_for_help,
            },
        )
        _, result = await notify(notif_context, send=True, personalize=False)
        return briefing.model_copy(
            update={"sent": result.sent, "sent_at": result.sent_at}
        )
    except Exception as exc:  # pragma: no cover - dispatch failure path
        logger.warning(
            "Day-1 briefing dispatch failed (%r); returning composed-only result.",
            exc,
        )
        return briefing.model_copy(update={"sent": False, "sent_at": None})
