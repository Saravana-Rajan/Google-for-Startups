"""Tech Interviewer 2 (Vikram) — Round 4 system-design AI interviewer.

Exposes three ADK leaf agents (question_generator, interviewer_runtime,
scorer) plus the convenience helper :func:`run_interview`. The runtime
agent drives a HeyGen streaming-avatar session in Vikram's persona, the
question generator plans the interview up front, and the scorer grades
the resulting transcript.

All three agents are leaf agents: ``output_schema`` is set and
``disallow_transfer_to_parent`` / ``disallow_transfer_to_peers`` are
both True, per the ADK rules for structured-output leaves.
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from .heygen_client import HeyGenClient, HeyGenClientError, HeyGenSession
from .prompts import (
    INTERVIEWER_SYSTEM_PROMPT,
    QUESTION_GENERATOR_SYSTEM_PROMPT,
    SCORER_SYSTEM_PROMPT,
)
from .schemas import (
    InterviewQuestionSet,
    InterviewResult,
    InterviewTranscript,
    InterviewTurn,
)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

_APP_NAME: str = "aanya-tech-interviewer-2"
_USER_ID: str = "aanya-system"
_MODEL: str = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")

# Vikram's HeyGen identity. Both env vars are wired so ops can swap voices
# / avatars without touching code. Defaults are HeyGen's public assets so
# dev environments work out of the box.
_DEFAULT_AVATAR_ID: str = os.getenv("HEYGEN_AVATAR_VIKRAM", "Wayne_20240711")
_DEFAULT_VOICE_ID: str = os.getenv("VOICE_ID_VIKRAM", "male_low_pitch_indian")


# ---------------------------------------------------------------------------
# ADK leaf agents
# ---------------------------------------------------------------------------

question_generator_agent: LlmAgent = LlmAgent(
    name="tech_interviewer_2_question_generator",
    model=_MODEL,
    instruction=QUESTION_GENERATOR_SYSTEM_PROMPT,
    output_schema=InterviewQuestionSet,
    description=(
        "Plans Vikram's Round 4 system-design / architecture question set"
        " (4-6 questions) calibrated to the candidate's seniority and JD."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

interviewer_runtime_agent: LlmAgent = LlmAgent(
    name="tech_interviewer_2_runtime",
    model=_MODEL,
    instruction=INTERVIEWER_SYSTEM_PROMPT,
    # The runtime agent emits InterviewTurn objects (one per Vikram-spoken
    # line). The orchestrator interleaves these with candidate transcript
    # chunks coming back from speech-to-text.
    output_schema=InterviewTurn,
    description=(
        "Live system-design interviewer persona (Vikram). Drives the"
        " HeyGen avatar conversation, pushing on hand-waving and"
        " probing trade-offs."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

scorer_agent: LlmAgent = LlmAgent(
    name="tech_interviewer_2_scorer",
    model=_MODEL,
    instruction=SCORER_SYSTEM_PROMPT,
    output_schema=InterviewResult,
    description=(
        "Grades Vikram's Round 4 system-design transcript on technical"
        " depth, communication, trade-off awareness, and ambiguity"
        " handling, returning a structured InterviewResult."
    ),
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


# ---------------------------------------------------------------------------
# run_interview — thin orchestration helper
# ---------------------------------------------------------------------------


def _build_question_generator_message(
    refined_jd: dict[str, Any],
    candidate_id: str,
    resume_score: dict[str, Any] | None,
    prior_round_scores: dict[str, Any] | None,
) -> types.Content:
    """Build the user turn that drives the question generator agent."""
    payload = {
        "refined_jd": refined_jd,
        "candidate_id": candidate_id,
        "resume_score": resume_score or {},
        "prior_round_scores": prior_round_scores or {},
    }
    return types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Plan the Round 4 (system design) interview question set "
                    "for the following candidate. Respond with a single JSON "
                    "object matching the InterviewQuestionSet schema.\n\n"
                    + json.dumps(payload, indent=2, ensure_ascii=False)
                ),
            ),
        ],
    )


def _build_scorer_message(transcript: InterviewTranscript) -> types.Content:
    """Build the user turn that drives the scorer agent."""
    return types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Grade the following Round 4 system-design interview "
                    "transcript. Return a single JSON object matching the "
                    "InterviewResult schema.\n\n"
                    + transcript.model_dump_json(indent=2)
                ),
            ),
        ],
    )


async def _run_leaf_agent(agent: LlmAgent, user_message: types.Content) -> str:
    """Run a leaf ADK agent in an in-memory runner and return its final text.

    Args:
        agent: The leaf ``LlmAgent`` to run.
        user_message: The single user turn to send.

    Returns:
        The concatenated text of the agent's final response.

    Raises:
        RuntimeError: If the agent produced no final response.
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
        raise RuntimeError(f"{agent.name} produced no final text response.")
    return final_text


async def generate_question_set(
    refined_jd: dict[str, Any],
    candidate_id: str,
    resume_score: dict[str, Any] | None = None,
    prior_round_scores: dict[str, Any] | None = None,
) -> InterviewQuestionSet:
    """Plan Vikram's question set for a single candidate.

    Args:
        refined_jd: Refined JD dict (output of :mod:`agents.jd_refiner`).
        candidate_id: Stable candidate identifier.
        resume_score: Optional ResumeScore dict for tailoring.
        prior_round_scores: Optional dict of prior-round scores keyed by
            round name (e.g. ``{"round_3_coding": {...}}``).

    Returns:
        A validated :class:`InterviewQuestionSet`.

    Raises:
        RuntimeError: If the agent's output cannot be parsed.
    """
    user_message = _build_question_generator_message(
        refined_jd=refined_jd,
        candidate_id=candidate_id,
        resume_score=resume_score,
        prior_round_scores=prior_round_scores,
    )
    raw = await _run_leaf_agent(question_generator_agent, user_message)
    try:
        return InterviewQuestionSet.model_validate_json(raw)
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError(
            f"Failed to parse InterviewQuestionSet from question generator: "
            f"{exc!r}\nRaw output: {raw[:1000]}"
        ) from exc


async def score_transcript(transcript: InterviewTranscript) -> InterviewResult:
    """Grade a completed interview transcript with the scorer agent.

    Args:
        transcript: Full :class:`InterviewTranscript` to grade.

    Returns:
        A validated :class:`InterviewResult`.

    Raises:
        RuntimeError: If the agent's output cannot be parsed.
    """
    user_message = _build_scorer_message(transcript)
    raw = await _run_leaf_agent(scorer_agent, user_message)
    try:
        return InterviewResult.model_validate_json(raw)
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError(
            f"Failed to parse InterviewResult from scorer: {exc!r}\n"
            f"Raw output: {raw[:1000]}"
        ) from exc


async def _open_heygen_session_or_none(
    avatar_id: str,
    voice_id: str,
) -> tuple[HeyGenClient, HeyGenSession] | None:
    """Best-effort HeyGen session opener.

    Returns ``None`` when ``HEYGEN_API_KEY`` is missing (typical in CI /
    local dev). The interview can still be planned and scored without a
    live avatar; only the runtime conversation needs HeyGen.
    """
    if not os.getenv("HEYGEN_API_KEY"):
        return None
    try:
        client = HeyGenClient()
        session = await client.create_session(avatar_id=avatar_id, voice_id=voice_id)
        return client, session
    except HeyGenClientError:
        # Surface as None so callers can decide whether to bail or
        # fall back to a text-only interview path.
        return None


async def run_interview(
    refined_jd: dict[str, Any],
    candidate_id: str,
    resume_score: dict[str, Any] | None = None,
    prior_round_scores: dict[str, Any] | None = None,
    *,
    avatar_id: str | None = None,
    voice_id: str | None = None,
) -> InterviewResult:
    """End-to-end Round 4 (system design) interview helper.

    The current implementation:

    1. Asks the question generator agent for a calibrated
       :class:`InterviewQuestionSet`.
    2. Optionally opens a HeyGen streaming session (skipped if
       ``HEYGEN_API_KEY`` is unset).
    3. Builds a *placeholder* :class:`InterviewTranscript` consisting of
       Vikram speaking each planned question. The full live-conversation
       loop (STT for the candidate, multi-turn dialogue, follow-ups) is
       owned by the orchestrator and the front-end -- this helper exists
       so the rest of the pipeline can be exercised end-to-end without
       a real candidate present.
    4. Sends the transcript to the scorer agent and returns the
       :class:`InterviewResult`.

    Args:
        refined_jd: Refined JD dict.
        candidate_id: Stable candidate identifier.
        resume_score: Optional ResumeScore dict.
        prior_round_scores: Optional dict of prior-round scores.
        avatar_id: Override for Vikram's HeyGen avatar id.
        voice_id: Override for Vikram's HeyGen voice id.

    Returns:
        The final :class:`InterviewResult`.
    """
    resolved_avatar = avatar_id or _DEFAULT_AVATAR_ID
    resolved_voice = voice_id or _DEFAULT_VOICE_ID

    question_set = await generate_question_set(
        refined_jd=refined_jd,
        candidate_id=candidate_id,
        resume_score=resume_score,
        prior_round_scores=prior_round_scores,
    )

    heygen_handle = await _open_heygen_session_or_none(
        avatar_id=resolved_avatar,
        voice_id=resolved_voice,
    )
    heygen_session_id: str | None = None
    try:
        if heygen_handle is not None:
            client, session = heygen_handle
            heygen_session_id = session.session_id
            # Speak the opener and the first question so a smoke-test
            # against a real HeyGen key actually moves Vikram's mouth.
            await client.speak(
                session,
                "Hi, I'm Vikram. We'll spend the next hour on system design.",
            )
            if question_set.questions:
                await client.speak(session, question_set.questions[0].prompt)

        # Placeholder transcript: Vikram reads each planned question.
        # The live multi-turn conversation is the orchestrator's job.
        turns: list[InterviewTurn] = []
        elapsed = 0.0
        for question in question_set.questions:
            turns.append(
                InterviewTurn(
                    question_id=question.question_id,
                    speaker="vikram",
                    text=question.prompt,
                    elapsed_seconds=elapsed,
                )
            )
            elapsed += float(question.time_minutes_target) * 60.0

        transcript = InterviewTranscript(
            candidate_id=candidate_id,
            question_set=question_set,
            turns=turns,
            heygen_session_id=heygen_session_id,
        )

        return await score_transcript(transcript)
    finally:
        if heygen_handle is not None:
            client, session = heygen_handle
            try:
                await client.close(session)
            except HeyGenClientError:
                # Closing on a dead session is non-fatal.
                pass


def new_invocation_id() -> str:
    """Return a fresh invocation id for use in pipeline-level tracing."""
    return f"interview-vikram-{uuid.uuid4()}"
