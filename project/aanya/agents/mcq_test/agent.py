"""MCQ Test Generator agent.

Defines :data:`mcq_test_agent`, an ADK :class:`LlmAgent` configured with a
strict ``output_schema=MCQTest`` so Gemini is forced to emit a fully
valid test paper.

Also exposes :func:`generate_mcq_test`, a thin async helper that wraps
the agent in an in-memory ADK ``Runner`` -- the same invocation pattern
used by ``agents.resume_scorer.score_resume`` so the codebase has one
canonical way of driving structured-output leaf agents.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from .prompts import MCQ_GENERATOR_SYSTEM_PROMPT
from .schemas import MCQTest

_APP_NAME = "aanya-mcq-test"
_USER_ID = "aanya-system"
_MODEL = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")


mcq_test_agent: LlmAgent = LlmAgent(
    name="mcq_test_agent",
    model=_MODEL,
    instruction=MCQ_GENERATOR_SYSTEM_PROMPT,
    output_schema=MCQTest,
    description=(
        "Generates a customised MCQ test paper from a refined JD. "
        "Emits a strict MCQTest JSON object."
    ),
    # Leaf agent producing structured output: ADK requires both transfer
    # flags pinned to True (output_schema disables LLM-controlled
    # transfer; we explicitly forbid it for clarity / safety).
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


def _build_user_message(
    refined_jd: dict[str, Any],
    *,
    test_id: str,
    job_id: str,
    num_questions: int,
    time_limit_minutes: int,
    generated_at: datetime,
) -> types.Content:
    """Build the multimodal user turn that drives the generator.

    The generator takes no binary attachments -- only a structured
    text part. We still go through ``types.Content`` because that is
    the contract :class:`Runner` expects.

    Args:
        refined_jd: The JD Refiner's output as a plain dict.
        test_id: Caller-assigned UUID for the resulting :class:`MCQTest`.
        job_id: FK to the Job this test is being generated for.
        num_questions: Number of questions to generate (one mark each).
        time_limit_minutes: Hard time cap for the candidate.
        generated_at: UTC timestamp the LLM should echo back into the
            ``generated_at`` field of :class:`MCQTest`.

    Returns:
        A user-role :class:`types.Content` containing one text part with
        the JD JSON, the bookkeeping fields, and the explicit instruction
        to emit a single ``MCQTest`` JSON object.
    """

    payload = {
        "test_id": test_id,
        "job_id": job_id,
        "num_questions": num_questions,
        "time_limit_minutes": time_limit_minutes,
        "generated_at": generated_at.isoformat(),
        "refined_jd": refined_jd,
    }
    text = (
        "Generate an MCQ paper for the following Refined Job Description "
        "using the bookkeeping fields supplied below.\n\n"
        f"{json.dumps(payload, indent=2, ensure_ascii=False, default=str)}\n\n"
        "Echo `id`, `job_id`, and `generated_at` verbatim into the output. "
        "Return a single JSON object matching the MCQTest schema -- no "
        "markdown fences, no prose."
    )
    return types.Content(role="user", parts=[types.Part(text=text)])


async def generate_mcq_test(
    refined_jd: dict[str, Any],
    num_questions: int = 30,
    time_limit_minutes: int = 30,
    *,
    job_id: str | None = None,
    test_id: str | None = None,
) -> MCQTest:
    """Generate an MCQ test paper from a refined JD.

    Spins up an in-memory ADK ``Runner`` around :data:`mcq_test_agent`,
    sends the JD plus bookkeeping as a single text user turn, drains the
    event stream, and parses the final response into a typed
    :class:`MCQTest`.

    Args:
        refined_jd: Refined Job Description dict produced upstream by the
            JD Refiner agent.
        num_questions: Number of questions to generate. Defaults to 30.
        time_limit_minutes: Time cap shown to the candidate. Defaults to 30.
        job_id: Caller-supplied Job id to associate with the test. A
            fresh UUID is minted if omitted (useful for tests / dry runs).
        test_id: Caller-supplied test id. A fresh UUID is minted if
            omitted.

    Returns:
        A validated :class:`MCQTest` with exactly ``num_questions``
        questions.

    Raises:
        RuntimeError: If the agent does not produce a final response, or
            if the final response is not parseable as a :class:`MCQTest`.
    """

    test_id = test_id or f"mcq-{uuid.uuid4()}"
    job_id = job_id or f"job-{uuid.uuid4()}"
    generated_at = datetime.now(tz=timezone.utc)

    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=_APP_NAME,
        user_id=_USER_ID,
    )
    runner = Runner(
        app_name=_APP_NAME,
        agent=mcq_test_agent,
        session_service=session_service,
    )

    user_message = _build_user_message(
        refined_jd,
        test_id=test_id,
        job_id=job_id,
        num_questions=num_questions,
        time_limit_minutes=time_limit_minutes,
        generated_at=generated_at,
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

    if not final_text:
        raise RuntimeError(
            "mcq_test_agent produced no final text response.",
        )

    try:
        return MCQTest.model_validate_json(final_text)
    except Exception as exc:  # pragma: no cover - defensive path
        raise RuntimeError(
            f"Failed to parse MCQTest from model output: {exc!r}\n"
            f"Raw output: {final_text[:1000]}",
        ) from exc


def new_invocation_id() -> str:
    """Return a fresh invocation id for use in pipeline-level tracing."""

    return f"mcq-{uuid.uuid4()}"


__all__ = ["mcq_test_agent", "generate_mcq_test", "new_invocation_id"]
