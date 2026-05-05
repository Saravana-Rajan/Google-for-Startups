"""HR + Salary Negotiator (Ananya) -- Round 5 of the HireJays funnel.

This module wires together four ADK ``LlmAgent`` instances that, in
sequence, take a refined JD + candidate context and emit a final
:class:`HRResult`:

1. ``behavioral_generator_agent`` -> :class:`BehavioralQuestionSet`
2. ``interviewer_runtime_agent`` -- live HeyGen-driven Q&A
3. ``negotiator_agent``           -> :class:`SalaryNegotiation` (one
   per round; orchestrated via
   :func:`agents.hr_negotiator.negotiation.negotiate_salary`)
4. ``scorer_agent``               -> :class:`HRResult`

The orchestrator helper :func:`run_hr_round` runs them end-to-end with
a HeyGen avatar session bracketing the interview + negotiation phases,
producing the persisted ``HRResult`` callers write to Firestore.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from . import heygen_client
from .negotiation import negotiate_salary
from .prompts import (
    BEHAVIORAL_GENERATOR_SYSTEM_PROMPT,
    INTERVIEWER_RUNTIME_SYSTEM_PROMPT,
    NEGOTIATOR_SYSTEM_PROMPT,
    SCORER_SYSTEM_PROMPT,
)
from .schemas import (
    BehavioralQuestionSet,
    BehavioralResponse,
    HRResult,
    HRSession,
    SalaryNegotiation,
)

logger = logging.getLogger(__name__)

_APP_NAME = "aanya-hr-negotiator"
_USER_ID = "aanya-system"
_MODEL: str = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")

# Default HeyGen identity for Ananya. Both are env-overridable so the
# demo team can swap to a paid avatar / voice without code changes.
_DEFAULT_AVATAR_ID = os.getenv("HEYGEN_AVATAR_ANANYA", "Anna_public_3_20240108")
_DEFAULT_VOICE_ID = os.getenv("VOICE_ID_ANANYA", "female_warm_indian")


# ---------------------------------------------------------------------------
# ADK leaf agents
# ---------------------------------------------------------------------------


behavioral_generator_agent: LlmAgent = LlmAgent(
    name="behavioral_generator_agent",
    model=_MODEL,
    instruction=BEHAVIORAL_GENERATOR_SYSTEM_PROMPT,
    output_schema=BehavioralQuestionSet,
    description=(
        "Generates a tailored 4-6 question behavioural interview set "
        "for Ananya, the HR + Salary Negotiator (Round 5)."
    ),
    # Leaf agent: never delegate.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


interviewer_runtime_agent: LlmAgent = LlmAgent(
    name="interviewer_runtime_agent",
    model=_MODEL,
    instruction=INTERVIEWER_RUNTIME_SYSTEM_PROMPT,
    description=(
        "Live conversational runtime for Ananya during the behavioural "
        "interview portion of Round 5. Drives the HeyGen avatar."
    ),
    # No output_schema: this agent produces free-form turns that are
    # streamed to the avatar; structured capture is done out of band.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


negotiator_agent: LlmAgent = LlmAgent(
    name="negotiator_agent",
    model=_MODEL,
    instruction=NEGOTIATOR_SYSTEM_PROMPT,
    output_schema=SalaryNegotiation,
    description=(
        "Closes the salary conversation for Round 5 by applying the "
        "four-branch negotiation policy within the JD's approved band."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


scorer_agent: LlmAgent = LlmAgent(
    name="hr_scorer_agent",
    model=_MODEL,
    instruction=SCORER_SYSTEM_PROMPT,
    output_schema=HRResult,
    description=(
        "Grades the full Ananya HR session (behavioural Q&A + salary "
        "negotiation) into a structured HRResult."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------


async def run_hr_round(
    refined_jd: dict[str, Any],
    candidate_id: str,
    candidate_expected_salary_lpa: float,
    prior_results: dict[str, Any] | None = None,
) -> HRResult:
    """Run the full Round-5 HR + salary flow end-to-end.

    Orchestration order:

    1. Generate behavioural questions tailored to the JD via
       ``behavioral_generator_agent``.
    2. Open a HeyGen Streaming Avatar session (or stub) for Ananya.
    3. Run the live interview through ``interviewer_runtime_agent`` --
       in this offline-friendly orchestrator we synthesise a single
       structured response per question (the live frontend replaces
       this with real ASR turns).
    4. Run the salary negotiation via :func:`negotiate_salary`, which
       drives ``negotiator_agent`` for up to 3 rounds.
    5. Close the HeyGen session.
    6. Grade the assembled :class:`HRSession` via ``scorer_agent`` and
       return the resulting :class:`HRResult`.

    Args:
        refined_jd: Refined JD dict (output of the JD Refiner).
        candidate_id: ``Candidate.id`` taking this round.
        candidate_expected_salary_lpa: The candidate's opening ask
            (INR LPA), captured upstream by the application form.
        prior_results: Optional bag of prior-round results (resume
            score, MCQ, coding, tech1, tech2). Passed to the scorer
            for context but never modified.

    Returns:
        Validated :class:`HRResult` ready to persist to Firestore.

    Raises:
        RuntimeError: If any sub-agent fails to emit parseable output.
    """

    job_id = str(refined_jd.get("id") or refined_jd.get("job_id") or f"job-{uuid.uuid4()}")
    salary_range = refined_jd.get("salary_range_lpa") or (0.0, 0.0)
    salary_band: tuple[float, float] = (float(salary_range[0]), float(salary_range[1]))

    # 1. Generate behavioural questions.
    question_set = await _generate_behavioral_questions(
        refined_jd=refined_jd,
        job_id=job_id,
        candidate_id=candidate_id,
    )

    # 2. Open the HeyGen avatar session.
    heygen_session_id = await heygen_client.create_session(
        avatar_id=question_set.avatar_id or _DEFAULT_AVATAR_ID,
        voice_id=question_set.voice_id or _DEFAULT_VOICE_ID,
    )
    started_at = datetime.now(tz=timezone.utc)

    # 3. Run the live interview. The live frontend replaces this with
    #    real ASR turns; offline we synthesise a placeholder per
    #    question so the session bundle is well-formed.
    behavioral_responses: list[BehavioralResponse] = []
    transcript_lines: list[str] = []
    for question in question_set.questions:
        await heygen_client.speak(heygen_session_id, question.text)
        placeholder = BehavioralResponse(
            question_id=question.id,
            transcript="(awaiting live ASR turn)",
            response_seconds=0.0,
            sentiment_signals={},
            follow_up_asked=False,
        )
        behavioral_responses.append(placeholder)
        transcript_lines.append(f"Ananya: {question.text}")
        transcript_lines.append(f"Candidate: {placeholder.transcript}")

    # 4. Salary negotiation.
    salary_negotiations = await negotiate_salary(
        jd_range_lpa=salary_band,
        candidate_ask_lpa=candidate_expected_salary_lpa,
        max_rounds=3,
    )
    for neg in salary_negotiations:
        line = (
            f"Negotiation r{neg.round_no}: candidate asked {neg.candidate_ask_lpa:.1f} LPA, "
            f"Ananya offered {neg.ananya_offer_lpa:.1f} LPA "
            f"({'agreed' if neg.agreed else 'open'}) -- {neg.reason_given}"
        )
        transcript_lines.append(line)

    # 5. Close the HeyGen session.
    await heygen_client.close_session(heygen_session_id)
    ended_at = datetime.now(tz=timezone.utc)

    # Assemble the session bundle.
    session = HRSession(
        id=f"hrsess-{uuid.uuid4()}",
        job_id=job_id,
        candidate_id=candidate_id,
        question_set_id=question_set.id,
        started_at=started_at,
        ended_at=ended_at,
        behavioral_responses=behavioral_responses,
        salary_negotiations=salary_negotiations,
        full_transcript="\n".join(transcript_lines),
        heygen_session_id=heygen_session_id,
    )

    # 6. Grade the session.
    return await _score_hr_session(
        session=session,
        question_set=question_set,
        refined_jd=refined_jd,
        prior_results=prior_results or {},
    )


# ---------------------------------------------------------------------------
# Sub-flow helpers
# ---------------------------------------------------------------------------


async def _generate_behavioral_questions(
    refined_jd: dict[str, Any],
    job_id: str,
    candidate_id: str,
) -> BehavioralQuestionSet:
    """Drive ``behavioral_generator_agent`` and stamp deterministic ids.

    Args:
        refined_jd: Refined JD dict to tailor questions to.
        job_id: ``Job.id`` to echo into the question set.
        candidate_id: ``Candidate.id`` to echo into the question set.

    Returns:
        Validated :class:`BehavioralQuestionSet`.

    Raises:
        RuntimeError: If the agent emits no parseable response.
    """

    payload = {
        "job_id": job_id,
        "candidate_id": candidate_id,
        "avatar_id": _DEFAULT_AVATAR_ID,
        "voice_id": _DEFAULT_VOICE_ID,
        "refined_jd": refined_jd,
    }
    user_message = types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Generate a behavioural question set tailored to the "
                    "following HireJays Round-5 hiring context. Inputs "
                    "(JSON):\n"
                    + json.dumps(payload, indent=2, ensure_ascii=False, default=str)
                    + "\n\nReturn ONE JSON object matching the "
                    "BehavioralQuestionSet schema. No commentary."
                ),
            ),
        ],
    )

    final_text = await _drive_single_turn_agent(
        agent=behavioral_generator_agent,
        user_message=user_message,
    )
    if not final_text:
        raise RuntimeError(
            "behavioral_generator_agent produced no final text response."
        )

    try:
        question_set = BehavioralQuestionSet.model_validate_json(final_text)
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError(
            f"Failed to parse BehavioralQuestionSet: {exc!r}\n"
            f"Raw output: {final_text[:1000]}"
        ) from exc

    # Stamp deterministic provenance the LLM can drift on.
    question_set.id = question_set.id or f"hrqs-{uuid.uuid4()}"
    question_set.job_id = job_id
    question_set.candidate_id = candidate_id
    question_set.avatar_id = question_set.avatar_id or _DEFAULT_AVATAR_ID
    question_set.voice_id = question_set.voice_id or _DEFAULT_VOICE_ID
    question_set.generated_at = datetime.now(tz=timezone.utc)
    return question_set


async def _score_hr_session(
    session: HRSession,
    question_set: BehavioralQuestionSet,
    refined_jd: dict[str, Any],
    prior_results: dict[str, Any],
) -> HRResult:
    """Drive ``scorer_agent`` over the assembled session bundle.

    Args:
        session: Completed :class:`HRSession`.
        question_set: The questions Ananya asked, for grader context.
        refined_jd: Refined JD dict for culture-fit calibration.
        prior_results: Bag of prior-round results, optional.

    Returns:
        Validated :class:`HRResult`.

    Raises:
        RuntimeError: If the agent emits no parseable response.
    """

    payload = {
        "session": session.model_dump(),
        "question_set": question_set.model_dump(),
        "refined_jd": refined_jd,
        "prior_results": prior_results,
    }
    user_message = types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Grade the following HireJays Round-5 HR session. "
                    "Inputs (JSON):\n"
                    + json.dumps(payload, indent=2, ensure_ascii=False, default=str)
                    + "\n\nReturn ONE JSON object matching the HRResult "
                    "schema. No commentary."
                ),
            ),
        ],
    )

    final_text = await _drive_single_turn_agent(
        agent=scorer_agent,
        user_message=user_message,
    )
    if not final_text:
        raise RuntimeError("scorer_agent produced no final text response.")

    try:
        result = HRResult.model_validate_json(final_text)
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError(
            f"Failed to parse HRResult: {exc!r}\n"
            f"Raw output: {final_text[:1000]}"
        ) from exc

    # Stamp the session linkage so the LLM can never desync the FK.
    result.session_id = session.id
    if session.salary_negotiations:
        last = session.salary_negotiations[-1]
        result.salary_agreed = last.agreed
        result.final_salary_lpa = last.ananya_offer_lpa if last.agreed else None
    else:
        result.salary_agreed = False
        result.final_salary_lpa = None
    return result


async def _drive_single_turn_agent(
    agent: LlmAgent,
    user_message: types.Content,
) -> str | None:
    """Run a single user turn through an ADK ``LlmAgent``.

    Args:
        agent: The agent to drive.
        user_message: The single-turn user message.

    Returns:
        Concatenated final-response text, or ``None`` if no final
        response was produced.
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
        if (
            event.is_final_response()
            and event.content
            and event.content.parts
        ):
            final_text = "".join(
                part.text
                for part in event.content.parts
                if part.text and not getattr(part, "thought", False)
            )
    return final_text


def new_invocation_id() -> str:
    """Return a fresh invocation id for pipeline-level tracing.

    Returns:
        A short, opaque trace id of the form ``"hr-<uuid>"``.
    """

    return f"hr-{uuid.uuid4()}"


__all__: list[str] = [
    "behavioral_generator_agent",
    "interviewer_runtime_agent",
    "negotiator_agent",
    "scorer_agent",
    "run_hr_round",
    "new_invocation_id",
]
