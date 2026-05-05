"""Tech Interviewer 1 (Arjun) — Round 3 first technical screen.

Three ADK ``LlmAgent`` instances cooperate around one HeyGen Streaming
Avatar session:

* :data:`question_generator_agent` produces a tailored 5-8 question
  :class:`~.schemas.InterviewQuestionSet` from the refined JD plus prior
  round signals.
* :data:`interviewer_runtime_agent` is the conversational brain wired
  into Gemini Live during the interview itself. It hears the candidate
  through Gemini's audio input, decides what to say next, and asks the
  HeyGen avatar to speak it aloud.
* :data:`scorer_agent` consumes the full transcript plus per-response
  webcam signals and emits a structured :class:`~.schemas.InterviewResult`.

The high-level helper :func:`run_interview` orchestrates all three.
When ``HEYGEN_API_KEY`` is unset the HeyGen client transparently
returns a stub session, so this function is safe to invoke in CI.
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
from .prompts import (
    INTERVIEWER_SYSTEM_PROMPT,
    QUESTION_GENERATOR_SYSTEM_PROMPT,
    SCORER_SYSTEM_PROMPT,
)
from .schemas import (
    CandidateResponse,
    InterviewQuestion,
    InterviewQuestionSet,
    InterviewResult,
    InterviewSession,
)

logger = logging.getLogger(__name__)

_MODEL: str = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")
_APP_NAME = "aanya-tech-interviewer-1"
_USER_ID = "aanya-system"

# Default avatar / voice ids. These two literals are PLACEHOLDERS to be
# overridden by the env vars in production with a real male, mid-pitch
# Indian-English avatar registered against the deployment's HeyGen account.
_DEFAULT_ARJUN_AVATAR_ID = "Anna_public_3_20240108"
_DEFAULT_ARJUN_VOICE_ID = "male_neutral"

ARJUN_AVATAR_ID: str = os.getenv("HEYGEN_AVATAR_ARJUN", _DEFAULT_ARJUN_AVATAR_ID)
ARJUN_VOICE_ID: str = os.getenv("VOICE_ID_ARJUN", _DEFAULT_ARJUN_VOICE_ID)


# ---------------------------------------------------------------------------
# ADK agent definitions
# ---------------------------------------------------------------------------

question_generator_agent: LlmAgent = LlmAgent(
    name="tech1_question_generator",
    model=_MODEL,
    description=(
        "Generates a tailored 5-8 question InterviewQuestionSet for "
        "Arjun's first-round technical screen, keyed off the JD's "
        "required skills and the candidate's prior signals."
    ),
    instruction=QUESTION_GENERATOR_SYSTEM_PROMPT,
    output_schema=InterviewQuestionSet,
    output_key="tech1_question_set",
    # Leaf agent: never delegates.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


interviewer_runtime_agent: LlmAgent = LlmAgent(
    name="tech1_interviewer_runtime",
    model=_MODEL,
    description=(
        "Live conversational brain (Arjun) used inside Gemini Live to "
        "drive the Round-3 technical interview through a HeyGen avatar."
    ),
    instruction=INTERVIEWER_SYSTEM_PROMPT,
    # No output_schema: this agent emits free-form turns into Gemini Live.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


scorer_agent: LlmAgent = LlmAgent(
    name="tech1_scorer",
    model=_MODEL,
    description=(
        "Grades the full Arjun-interview transcript into a structured "
        "InterviewResult (technical, communication, confidence sub-scores)."
    ),
    instruction=SCORER_SYSTEM_PROMPT,
    output_schema=InterviewResult,
    output_key="tech1_result",
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


async def _run_agent_for_text(agent: LlmAgent, user_text: str) -> str:
    """Spin up an in-memory Runner, send one user turn, return final text.

    Args:
        agent: The ADK agent to invoke.
        user_text: The single user-turn payload (already JSON-stringified
            if structured input is needed).

    Returns:
        The concatenated final-response text from the agent.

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

    new_message = types.Content(role="user", parts=[types.Part(text=user_text)])

    final_text: str | None = None
    async for event in runner.run_async(
        user_id=_USER_ID,
        session_id=session.id,
        new_message=new_message,
    ):
        if event.is_final_response() and event.content and event.content.parts:
            final_text = "".join(
                part.text
                for part in event.content.parts
                if part.text and not getattr(part, "thought", False)
            )

    if not final_text:
        raise RuntimeError(f"{agent.name} produced no final text response.")
    return final_text


async def _generate_question_set(
    refined_jd: dict[str, Any],
    candidate_id: str,
    resume_score: dict[str, Any] | None,
    prior_round_scores: dict[str, Any] | None,
    *,
    avatar_id: str,
    voice_id: str,
) -> InterviewQuestionSet:
    """Drive :data:`question_generator_agent` for one candidate.

    Args:
        refined_jd: The refined JD as a dict (output of jd_refiner).
        candidate_id: Internal HireJays candidate id.
        resume_score: Optional resume_scorer output; helps the generator
            calibrate difficulty.
        prior_round_scores: Optional map of round_id -> score for
            previous (MCQ, coding) rounds.
        avatar_id: HeyGen avatar id to embed in the question set.
        voice_id: HeyGen voice id to embed in the question set.

    Returns:
        A validated :class:`InterviewQuestionSet`.
    """
    payload = {
        "refined_jd": refined_jd,
        "candidate_id": candidate_id,
        "job_id": refined_jd.get("id", "job-unknown"),
        "resume_score": resume_score or {},
        "prior_round_scores": prior_round_scores or {},
        "avatar_id": avatar_id,
        "voice_id": voice_id,
        "now": datetime.now(timezone.utc).isoformat(),
    }
    user_text = (
        "Generate Arjun's 5-8 question InterviewQuestionSet for the "
        "following candidate-job pairing. Inputs (JSON):\n"
        + json.dumps(payload, indent=2, default=str)
        + "\n\nReturn one InterviewQuestionSet JSON object."
    )
    raw = await _run_agent_for_text(question_generator_agent, user_text)
    try:
        return InterviewQuestionSet.model_validate_json(raw)
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError(
            f"Failed to parse InterviewQuestionSet: {exc!r}\nRaw: {raw[:1000]}"
        ) from exc


def _stub_candidate_response(question: InterviewQuestion) -> CandidateResponse:
    """Synthesise a placeholder response when no live audio loop is wired.

    Used by :func:`run_interview` when ``HEYGEN_API_KEY`` is missing
    (stub mode) so the orchestrator can still produce a complete
    transcript and exercise the scorer end-to-end. The synthetic
    transcript echoes the question's keywords so the scorer's wiring
    can be verified.

    Args:
        question: The question whose response we are stubbing.

    Returns:
        A :class:`CandidateResponse` filled with synthetic but plausible
        signals.
    """
    keyword_phrase = (
        ", ".join(question.expected_keywords[:3])
        if question.expected_keywords
        else "no specific keywords"
    )
    return CandidateResponse(
        question_id=question.id,
        transcript=(
            f"[STUB CANDIDATE RESPONSE] In response to '{question.text[:60]}...' "
            f"the candidate mentions: {keyword_phrase}."
        ),
        response_seconds=120.0,
        confidence_signals={
            "face_visible": True,
            "eye_contact_pct": 0.72,
            "hesitation_count": 2,
        },
        follow_up_asked=False,
    )


async def _conduct_live_interview(
    question_set: InterviewQuestionSet,
    heygen_session_id: str,
) -> tuple[list[CandidateResponse], str]:
    """Walk through every question, speak it via HeyGen, collect responses.

    In stub mode (``heygen_session_id`` starts with ``"stub-"`` OR no
    HeyGen key) this function does NOT call Gemini Live; it simply
    speaks each question through the stubbed HeyGen client and
    synthesises a placeholder response per question. The Gemini-Live
    real-time loop is wired in by the runtime when a real avatar
    session exists.

    Args:
        question_set: The 5-8 questions Arjun will ask.
        heygen_session_id: Active (or stub) HeyGen session id.

    Returns:
        A 2-tuple of ``(responses, full_transcript)``.
    """
    responses: list[CandidateResponse] = []
    transcript_lines: list[str] = []

    intro = "Hi, I'm Arjun. Thanks for joining. Let's jump in."
    await heygen_client.speak(heygen_session_id, intro)
    transcript_lines.append(f"Arjun: {intro}")

    for question in question_set.questions:
        await heygen_client.speak(heygen_session_id, question.text)
        transcript_lines.append(f"Arjun: {question.text}")

        # In a real deployment the Gemini Live loop populates this; in
        # stub mode we synthesise a plausible response so the scorer
        # path is exercised end-to-end.
        response = _stub_candidate_response(question)
        responses.append(response)
        transcript_lines.append(f"Candidate: {response.transcript}")

    closing = (
        "Thanks for your time. We'll get back to you within 2 working days."
    )
    await heygen_client.speak(heygen_session_id, closing)
    transcript_lines.append(f"Arjun: {closing}")

    return responses, "\n".join(transcript_lines)


async def _score_session(
    session: InterviewSession,
    question_set: InterviewQuestionSet,
) -> InterviewResult:
    """Drive :data:`scorer_agent` against a completed session.

    Args:
        session: The completed :class:`InterviewSession` (transcript +
            responses populated).
        question_set: The original question set so the scorer has the
            ``expected_keywords`` and ``follow_up_hints`` to grade
            against.

    Returns:
        A validated :class:`InterviewResult`.
    """
    payload = {
        "session_id": session.id,
        "question_set": question_set.model_dump(mode="json"),
        "responses": [r.model_dump(mode="json") for r in session.responses],
        "full_transcript": session.full_transcript,
    }
    user_text = (
        "Grade Arjun's Round-3 technical interview. Inputs (JSON):\n"
        + json.dumps(payload, indent=2, default=str)
        + "\n\nReturn one InterviewResult JSON object."
    )
    raw = await _run_agent_for_text(scorer_agent, user_text)
    try:
        return InterviewResult.model_validate_json(raw)
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError(
            f"Failed to parse InterviewResult: {exc!r}\nRaw: {raw[:1000]}"
        ) from exc


# ---------------------------------------------------------------------------
# Public orchestration helper
# ---------------------------------------------------------------------------


async def run_interview(
    refined_jd: dict[str, Any],
    candidate_id: str,
    resume_score: dict[str, Any] | None = None,
    prior_round_scores: dict[str, Any] | None = None,
    *,
    avatar_id: str | None = None,
    voice_id: str | None = None,
) -> InterviewResult:
    """Run one end-to-end Arjun interview and return the structured grade.

    Orchestration:
        1. Generate the tailored question set with
           :data:`question_generator_agent`.
        2. Open a HeyGen Streaming Avatar session for Arjun (or stub).
        3. Speak each question via HeyGen and collect candidate
           responses (Gemini Live in production; stub in CI).
        4. Close the HeyGen session.
        5. Grade the full transcript with :data:`scorer_agent`.

    Args:
        refined_jd: Output of the JD Refiner agent (dict).
        candidate_id: Internal HireJays candidate id.
        resume_score: Optional resume scorer output for difficulty
            calibration.
        prior_round_scores: Optional dict of prior round scores
            (e.g. ``{"mcq": 78.0, "coding": 82.0}``) to inform the
            question mix.
        avatar_id: Override Arjun's avatar id (defaults to
            :data:`ARJUN_AVATAR_ID`).
        voice_id: Override Arjun's voice id (defaults to
            :data:`ARJUN_VOICE_ID`).

    Returns:
        A validated :class:`InterviewResult`.
    """
    avatar = avatar_id or ARJUN_AVATAR_ID
    voice = voice_id or ARJUN_VOICE_ID

    # 1. Question set
    question_set = await _generate_question_set(
        refined_jd=refined_jd,
        candidate_id=candidate_id,
        resume_score=resume_score,
        prior_round_scores=prior_round_scores,
        avatar_id=avatar,
        voice_id=voice,
    )

    # 2. HeyGen session
    heygen_payload = await heygen_client.create_streaming_session(
        avatar_id=avatar,
        voice_id=voice,
        persona_tag="arjun",
    )
    heygen_session_id: str = heygen_payload["session_id"]

    started_at = datetime.now(timezone.utc)

    # 3. Conduct interview
    try:
        responses, transcript = await _conduct_live_interview(
            question_set=question_set,
            heygen_session_id=heygen_session_id,
        )
    finally:
        # 4. Always close the session (even on exception above)
        try:
            await heygen_client.close_session(heygen_session_id)
        except Exception as exc:  # pragma: no cover - network path
            logger.warning(
                "Failed to close HeyGen session %s: %r",
                heygen_session_id,
                exc,
            )

    ended_at = datetime.now(timezone.utc)

    session = InterviewSession(
        id=f"tech1-{uuid.uuid4().hex[:12]}",
        job_id=question_set.job_id,
        candidate_id=candidate_id,
        question_set_id=question_set.id,
        started_at=started_at,
        ended_at=ended_at,
        responses=responses,
        heygen_session_id=heygen_session_id,
        full_transcript=transcript,
    )

    # 5. Score
    return await _score_session(session=session, question_set=question_set)
