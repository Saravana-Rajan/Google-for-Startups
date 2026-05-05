"""Unit and (skipped) integration tests for the Resume Scorer agent."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from google.genai import types
from pydantic import ValidationError

from agents.resume_scorer import ResumeScore, resume_scorer_agent, score_resume

FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "fixtures"
    / "resumes"
)

SAMPLE_REFINED_JD: dict[str, Any] = {
    "title": "Senior Backend Engineer (Python)",
    "location": "Bengaluru, India (Hybrid)",
    "experience_years": {"min": 3, "max": 6},
    "must_have_skills": [
        "Python",
        "FastAPI",
        "PostgreSQL",
        "AWS or GCP",
        "REST APIs",
    ],
    "nice_to_have_skills": [
        "Django",
        "asyncio",
        "Docker",
        "Kubernetes",
        "Open source contributions",
    ],
    "responsibilities": [
        "Own backend services end-to-end",
        "Design schemas and APIs",
        "Mentor junior engineers",
    ],
    "compensation_range_lpa": {"min": 28, "max": 45},
}


# ---------------------------------------------------------------------------
# Schema-level unit tests
# ---------------------------------------------------------------------------


def test_resume_score_schema_accepts_well_formed_payload() -> None:
    """A well-formed payload should validate cleanly."""
    score = ResumeScore(
        overall_score=82,
        skills_score=85,
        experience_score=80,
        education_score=90,
        culture_fit_score=75,
        reasoning=(
            "Strong Python + FastAPI background with relevant domain "
            "experience and a Tier-1 CS degree."
        ),
        strengths=[
            "4 years FastAPI in production",
            "Owns PostgreSQL migrations",
            "IIT Bombay CS",
        ],
        concerns=["Limited Kubernetes exposure"],
        matched_skills=["Python", "FastAPI", "PostgreSQL", "AWS"],
        missing_skills=["Kubernetes"],
        recommendation="shortlist",
    )
    assert score.overall_score == 82
    assert score.recommendation == "shortlist"
    assert "FastAPI" in score.matched_skills


@pytest.mark.parametrize("bad_score", [-1, 101, 150])
def test_resume_score_rejects_out_of_range_scores(bad_score: int) -> None:
    """Pydantic must reject scores outside the 0-100 band."""
    with pytest.raises(ValidationError):
        ResumeScore(
            overall_score=bad_score,
            skills_score=50,
            experience_score=50,
            education_score=50,
            culture_fit_score=50,
            reasoning="x",
            strengths=["a"],
            concerns=[],
            matched_skills=[],
            missing_skills=[],
            recommendation="maybe",
        )


def test_resume_score_rejects_invalid_recommendation() -> None:
    """``recommendation`` is constrained to the literal set."""
    with pytest.raises(ValidationError):
        ResumeScore(
            overall_score=70,
            skills_score=70,
            experience_score=70,
            education_score=70,
            culture_fit_score=70,
            reasoning="x",
            strengths=["a"],
            concerns=[],
            matched_skills=[],
            missing_skills=[],
            recommendation="hire",  # type: ignore[arg-type]
        )


# ---------------------------------------------------------------------------
# Agent-instantiation unit tests
# ---------------------------------------------------------------------------


def test_resume_scorer_agent_is_configured() -> None:
    """The exported ADK agent has the expected wiring."""
    assert resume_scorer_agent.name == "resume_scorer_agent"
    assert resume_scorer_agent.model == "gemini-2.5-flash"
    assert resume_scorer_agent.output_schema is ResumeScore
    assert resume_scorer_agent.disallow_transfer_to_parent is True
    assert resume_scorer_agent.disallow_transfer_to_peers is True
    # Sanity: the system prompt mentions the weighting; otherwise the wrong
    # constant got wired up.
    assert "skills_score" in (resume_scorer_agent.instruction or "")


def test_score_resume_is_a_coroutine_function() -> None:
    """``score_resume`` must be an async function so callers can await it."""
    assert asyncio.iscoroutinefunction(score_resume)


def test_score_resume_invokes_runner_without_live_call() -> None:
    """Drive ``score_resume`` end-to-end with the Runner mocked out.

    This proves the helper instantiates correctly, builds the multimodal
    user message, parses the agent's final response, and returns a typed
    :class:`ResumeScore` -- all without making a real Gemini call.
    """
    fake_score = ResumeScore(
        overall_score=88,
        skills_score=90,
        experience_score=85,
        education_score=90,
        culture_fit_score=85,
        reasoning="Strong fit on every required dimension.",
        strengths=["FastAPI", "PostgreSQL", "AWS"],
        concerns=[],
        matched_skills=["Python", "FastAPI", "PostgreSQL", "AWS"],
        missing_skills=[],
        recommendation="shortlist",
    )

    final_event = MagicMock()
    final_event.is_final_response.return_value = True
    final_part = MagicMock()
    final_part.text = fake_score.model_dump_json()
    final_part.thought = False
    final_event.content = MagicMock(parts=[final_part])

    async def fake_run_async(**_kwargs):  # noqa: ANN003 - test stub
        yield final_event

    with patch(
        "agents.resume_scorer.agent.Runner"
    ) as mock_runner_cls, patch(
        "agents.resume_scorer.agent.InMemorySessionService"
    ) as mock_session_cls:
        mock_session = MagicMock(id="sess-1")
        mock_session_service = MagicMock()
        mock_session_service.create_session = AsyncMock(return_value=mock_session)
        mock_session_cls.return_value = mock_session_service

        mock_runner = MagicMock()
        mock_runner.run_async = fake_run_async
        mock_runner_cls.return_value = mock_runner

        result = asyncio.run(
            score_resume(
                pdf_bytes=b"%PDF-1.4 fake bytes",
                refined_jd=SAMPLE_REFINED_JD,
            )
        )

    assert isinstance(result, ResumeScore)
    assert result.overall_score == 88
    assert result.recommendation == "shortlist"

    # The runner must have been constructed with the scorer agent.
    mock_runner_cls.assert_called_once()
    _, kwargs = mock_runner_cls.call_args
    assert kwargs["agent"] is resume_scorer_agent


def test_build_user_message_attaches_pdf_and_jd() -> None:
    """Internal helper attaches PDF as inline_data and JD as a text part."""
    from agents.resume_scorer.agent import _build_user_message

    pdf_bytes = b"%PDF-1.4 test"
    msg = _build_user_message(pdf_bytes, SAMPLE_REFINED_JD)

    assert msg.role == "user"
    assert len(msg.parts) == 2

    pdf_part, jd_part = msg.parts
    assert isinstance(pdf_part, types.Part)
    assert pdf_part.inline_data is not None
    assert pdf_part.inline_data.mime_type == "application/pdf"
    assert pdf_part.inline_data.data == pdf_bytes

    assert jd_part.text is not None
    assert "Refined Job Description" in jd_part.text
    assert SAMPLE_REFINED_JD["title"] in jd_part.text


# ---------------------------------------------------------------------------
# Integration test (skipped by default; needs Vertex AI credentials).
# ---------------------------------------------------------------------------


@pytest.mark.skip(reason="needs Vertex AI credentials")
def test_score_real_strong_resume_against_jd() -> None:
    """End-to-end smoke test against the live Vertex AI Gemini endpoint.

    Run manually with::

        GOOGLE_GENAI_USE_VERTEXAI=true \\
        GOOGLE_CLOUD_PROJECT=gemini-enterprise-475109 \\
        GOOGLE_CLOUD_LOCATION=us-central1 \\
        pytest tests/test_resume_scorer.py::test_score_real_strong_resume_against_jd \\
            -k "not skip"

    The strong sample resume should comfortably score in the shortlist band
    (>=80) against ``SAMPLE_REFINED_JD``.
    """
    pdf_path = FIXTURES_DIR / "sample_python_dev_strong.pdf"
    pdf_bytes = pdf_path.read_bytes()

    score = asyncio.run(score_resume(pdf_bytes, SAMPLE_REFINED_JD))

    assert isinstance(score, ResumeScore)
    assert score.overall_score >= 80
    assert score.recommendation == "shortlist"
    assert "Python" in score.matched_skills
