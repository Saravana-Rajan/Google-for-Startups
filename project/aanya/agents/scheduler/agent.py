"""Scheduler agent for HireJays.

The scheduler turns a :class:`SchedulingRequest` into a booked
:class:`ScheduledInterview`. It is split into three layers:

1. A deterministic Google Calendar adapter (``google_calendar.py``)
   that handles freebusy lookup, slot selection, and event insertion.
2. A small LLM event drafter (:data:`event_drafter_agent`) that
   produces the warm, professional title and description placed on
   the invite.
3. A thin orchestrator (:func:`schedule_interview`) that wires the
   two together and returns the final :class:`ScheduledInterview`.

The orchestrator is what the coordinator calls; the LlmAgent is
exported for ADK-driven flows that want the same drafting capability
behind a tool.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Optional

from pydantic import BaseModel, Field

from .google_calendar import create_event, find_common_slot
from .prompts import SCHEDULER_SYSTEM_PROMPT
from .schemas import (
    AvailabilityWindow,
    InterviewSlot,
    ScheduledInterview,
    SchedulingRequest,
)

logger = logging.getLogger(__name__)

MODEL_NAME = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")


# ---------------------------------------------------------------------------
# LLM output schema
# ---------------------------------------------------------------------------


class EventDraft(BaseModel):
    """Structured LLM output for the calendar invite copy."""

    title: str = Field(description="Subject line for the invite (<=60 chars).")
    description: str = Field(
        description="Plain-text body of the invite, 3-6 short paragraphs.",
    )
    agenda_bullets: list[str] = Field(
        description="3-5 short topic strings for the interviewer.",
        min_length=1,
    )


_ROUND_LABELS = {
    "tech1": "Technical Round 1",
    "tech2": "Technical Round 2",
    "hr": "HR Round",
}


def _fallback_draft(req: SchedulingRequest) -> EventDraft:
    """Deterministic event copy used when the LLM is not invoked.

    This is what the orchestrator uses in stub / offline mode and as
    a last-resort fallback if the LLM call fails. It keeps the demo
    looking polished even with zero network access.
    """
    label = _ROUND_LABELS.get(req.interview_round, "Interview")
    title = f"{label} - {req.candidate_name} - {req.title}"[:60]
    description = (
        f"Hi {req.candidate_name.split()[0]},\n\n"
        f"Thank you for your interest in the {req.title} role. We have "
        f"scheduled your {label.lower()} for {req.duration_minutes} minutes.\n\n"
        f"{req.description}\n\n"
        "Please join the Google Meet link a couple of minutes early and "
        "have a stable internet connection. If you have any questions "
        "before the call, just reply to this invite and our team will "
        "get back to you.\n\nLooking forward to speaking with you."
    )
    if req.interview_round == "hr":
        bullets = [
            "Background and motivation",
            "Role expectations and team fit",
            "Compensation and benefits",
            "Notice period and joining timeline",
        ]
    elif req.interview_round == "tech2":
        bullets = [
            "System design discussion",
            "Past project deep-dive",
            "Architecture and scaling tradeoffs",
            "Open Q&A on the role",
        ]
    else:  # tech1
        bullets = [
            "Coding warm-up question",
            "Data structures and algorithms",
            "Walkthrough of a recent project",
            "Open Q&A on the role",
        ]
    return EventDraft(title=title, description=description, agenda_bullets=bullets)


# ---------------------------------------------------------------------------
# ADK LlmAgent wiring (best effort - falls back gracefully)
# ---------------------------------------------------------------------------


event_drafter_agent: Optional[Any] = None

try:
    from google.adk.agents import LlmAgent

    event_drafter_agent = LlmAgent(
        name="scheduler_event_drafter",
        model=MODEL_NAME,
        description=(
            "Drafts the warm, professional title and description placed "
            "on a candidate's interview Google Calendar invite."
        ),
        instruction=SCHEDULER_SYSTEM_PROMPT,
        output_schema=EventDraft,
        output_key="event_draft",
        # output_schema disables LLM-controlled transfer; pin both flags so
        # the agent runs in SingleFlow.
        disallow_transfer_to_parent=True,
        disallow_transfer_to_peers=True,
    )
except ImportError as exc:  # pragma: no cover - depends on install
    logger.warning(
        "google-adk not importable (%s); event_drafter_agent unavailable. "
        "schedule_interview() will use the deterministic fallback copy.",
        exc,
    )


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------


async def _draft_event_copy(req: SchedulingRequest) -> EventDraft:
    """Run the LLM event drafter, falling back to a deterministic draft.

    The LLM call is best-effort: if ADK is missing, the model is
    unavailable, or the response can't be coerced to :class:`EventDraft`
    we transparently use :func:`_fallback_draft`.
    """
    if event_drafter_agent is None:
        return _fallback_draft(req)

    if os.getenv("AANYA_SCHEDULER_FORCE_STUB") == "1":
        return _fallback_draft(req)

    payload = {
        "candidate_name": req.candidate_name,
        "interview_round": req.interview_round,
        "duration_minutes": req.duration_minutes,
        "job_title": req.title,
        "company_name": "Acme Tech",
        "recruiter_notes": req.description,
    }

    try:  # pragma: no cover - depends on live model
        from google.adk.runners import InMemoryRunner

        runner = InMemoryRunner(agent=event_drafter_agent)
        async for event in runner.run_async(
            user_id="scheduler",
            session_id="draft",
            new_message={"text": json.dumps(payload)},
        ):
            if event.is_final_response() and event.content:
                raw = (
                    event.content.parts[0].text
                    if event.content.parts
                    else None
                )
                if raw:
                    return EventDraft.model_validate_json(raw)
    except Exception as exc:  # noqa: BLE001 - best-effort drafting
        logger.warning("LLM event draft failed (%s); using fallback copy.", exc)

    return _fallback_draft(req)


async def schedule_interview(req: SchedulingRequest) -> ScheduledInterview:
    """Find a common slot, book it, and return the booking record.

    The orchestration is intentionally linear:

    1. Ask the LLM (or the deterministic fallback) for a polished
       title and description.
    2. Walk every interviewer + the candidate's freebusy and pick the
       earliest mutually-available slot before ``deadline_date``.
    3. Insert a Calendar event for that slot, optionally with a
       Google Meet conference link attached.

    Args:
        req: Inbound :class:`SchedulingRequest` from the coordinator.

    Returns:
        A :class:`ScheduledInterview` ready to hand to the auto_notifier.

    Raises:
        RuntimeError: If no common slot exists before the deadline.
    """
    logger.info(
        "Scheduling %s interview for %s (deadline=%s, duration=%d min)",
        req.interview_round,
        req.candidate_email,
        req.deadline_date,
        req.duration_minutes,
    )

    draft = await _draft_event_copy(req)

    all_emails = list(req.interviewer_emails) + [req.candidate_email]
    slot = await find_common_slot(
        emails=all_emails,
        duration_minutes=req.duration_minutes,
        deadline=req.deadline_date,
    )
    if slot is None:
        raise RuntimeError(
            f"no common interview slot available before {req.deadline_date} "
            f"for attendees {all_emails}"
        )

    # find_common_slot uses the input ordering as (interviewers..., candidate);
    # rebind explicitly so the booked event always reflects the request.
    slot = InterviewSlot(
        start_time=slot.start_time,
        end_time=slot.end_time,
        duration_minutes=slot.duration_minutes,
        interviewer_emails=req.interviewer_emails,
        candidate_email=req.candidate_email,
    )

    booked = await create_event(
        slot=slot,
        title=draft.title,
        description=draft.description,
        with_meet=req.require_meet_link,
    )
    logger.info(
        "Booked %s as event %s (%s -> %s)",
        req.interview_round,
        booked.event_id,
        booked.start_time.isoformat(),
        booked.end_time.isoformat(),
    )
    return booked


# ---------------------------------------------------------------------------
# ADK tool wrapper
# ---------------------------------------------------------------------------


async def schedule_interview_tool(request_json: str) -> str:
    """ADK tool wrapper around :func:`schedule_interview`.

    Args:
        request_json: JSON-encoded :class:`SchedulingRequest`.

    Returns:
        JSON-encoded :class:`ScheduledInterview` (or an error envelope).
    """
    try:
        req = SchedulingRequest.model_validate_json(request_json)
    except Exception as exc:  # noqa: BLE001 - convert to JSON error envelope
        return json.dumps({"error": f"invalid scheduling request: {exc}"})

    try:
        booked = await schedule_interview(req)
    except Exception as exc:  # noqa: BLE001 - convert to JSON error envelope
        return json.dumps({"error": str(exc)})

    return booked.model_dump_json()


__all__ = [
    "EventDraft",
    "MODEL_NAME",
    "AvailabilityWindow",
    "InterviewSlot",
    "ScheduledInterview",
    "SchedulingRequest",
    "event_drafter_agent",
    "schedule_interview",
    "schedule_interview_tool",
]
