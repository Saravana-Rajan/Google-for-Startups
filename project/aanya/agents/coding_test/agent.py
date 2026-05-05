"""Coding Test Engine — generates a tailored coding test from a refined JD.

Defines :data:`coding_test_agent`, an ADK :class:`LlmAgent` that emits a
structured :class:`~agents.coding_test.schemas.CodingTest`, and the
convenience helper :func:`generate_coding_test` which spins up an
in-memory ADK ``Runner`` so callers can pass a refined JD dict and get a
typed :class:`CodingTest` back.

The grading half of the engine lives in
:mod:`agents.coding_test.grader`; this module is purely the LLM-facing
problem generator.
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

from .prompts import CODING_PROBLEM_GENERATOR_SYSTEM_PROMPT
from .schemas import CodingTest

_APP_NAME = "aanya-coding-test"
_USER_ID = "aanya-system"
_MODEL: str = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")


coding_test_agent: LlmAgent = LlmAgent(
    name="coding_test_agent",
    model=_MODEL,
    instruction=CODING_PROBLEM_GENERATOR_SYSTEM_PROMPT,
    output_schema=CodingTest,
    description=(
        "Generates a tailored coding test (default 2 problems) for a refined "
        "JD, with per-language starter code and 8 graded test cases per "
        "problem."
    ),
    # Leaf agent — the test generator never delegates.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


def _build_user_message(
    refined_jd: dict[str, Any],
    num_problems: int,
    time_limit_minutes: int,
    job_id: str,
) -> types.Content:
    """Construct the single user turn for the coding test generator.

    Args:
        refined_jd: Refined JD dict (output of the JD Refiner).
        num_problems: How many problems to generate (default 2).
        time_limit_minutes: Total wall-clock budget for the test.
        job_id: ``Job.id`` to echo into the resulting :class:`CodingTest`.

    Returns:
        A single-part text :class:`types.Content` user message embedding
        the JD JSON and the generation parameters.
    """

    payload = {
        "job_id": job_id,
        "num_problems": num_problems,
        "total_time_minutes": time_limit_minutes,
        "refined_jd": refined_jd,
    }
    return types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Generate a coding test for the following HireJays hiring "
                    "round. Inputs (JSON):\n"
                    + json.dumps(payload, indent=2, ensure_ascii=False, default=str)
                    + "\n\nReturn ONE JSON object matching the CodingTest "
                    "schema. No commentary."
                ),
            ),
        ],
    )


async def generate_coding_test(
    refined_jd: dict[str, Any],
    num_problems: int = 2,
    time_limit_minutes: int = 60,
    job_id: str | None = None,
) -> CodingTest:
    """Generate a tailored coding test for the given refined JD.

    Spins up an in-memory ADK :class:`Runner` around
    :data:`coding_test_agent`, sends the JD as a single user turn, drains
    the event stream, parses the final response, and patches in
    deterministic ``id`` / ``job_id`` / ``generated_at`` /
    ``generation_seed`` values so callers can persist the result
    immediately.

    Args:
        refined_jd: Refined JD dict produced upstream by the JD Refiner.
        num_problems: Number of problems to generate (default 2).
        time_limit_minutes: Wall-clock budget for the candidate.
        job_id: Optional ``Job.id`` to attach. When ``None``, a fresh
            UUID is generated so the result still validates.

    Returns:
        A validated :class:`CodingTest` ready to write into Firestore.

    Raises:
        RuntimeError: If the agent emits no final text response, or if
            the response is not parseable as a :class:`CodingTest`.
    """

    resolved_job_id = job_id or f"job-{uuid.uuid4()}"

    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=_APP_NAME,
        user_id=_USER_ID,
    )
    runner = Runner(
        app_name=_APP_NAME,
        agent=coding_test_agent,
        session_service=session_service,
    )

    user_message = _build_user_message(
        refined_jd=refined_jd,
        num_problems=num_problems,
        time_limit_minutes=time_limit_minutes,
        job_id=resolved_job_id,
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
            "coding_test_agent produced no final text response."
        )

    try:
        test = CodingTest.model_validate_json(final_text)
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError(
            f"Failed to parse CodingTest from model output: {exc!r}\n"
            f"Raw output: {final_text[:1000]}"
        ) from exc

    # Stamp deterministic provenance fields the LLM can drift on.
    test.id = test.id or f"ctest-{uuid.uuid4()}"
    test.job_id = resolved_job_id
    test.generated_at = datetime.now(tz=timezone.utc)
    seed = dict(test.generation_seed or {})
    seed.setdefault("seniority", refined_jd.get("seniority"))
    seed.setdefault("required_skills", refined_jd.get("required_skills", []))
    seed.setdefault("num_problems", num_problems)
    test.generation_seed = seed

    return test


def new_invocation_id() -> str:
    """Return a fresh invocation id for use in pipeline-level tracing.

    Returns:
        A short, opaque trace id of the form ``"coding-<uuid>"``.
    """

    return f"coding-{uuid.uuid4()}"


__all__: list[str] = [
    "coding_test_agent",
    "generate_coding_test",
    "new_invocation_id",
]
