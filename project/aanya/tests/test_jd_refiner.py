"""Unit tests for the JD Refiner agent."""

from __future__ import annotations

import pytest
from google.adk.agents.llm_agent import LlmAgent

from aanya.agents.jd_refiner import RefinedJD, jd_refiner_agent


def test_jd_refiner_is_llm_agent() -> None:
    """The JD Refiner must be an ADK ``LlmAgent`` instance."""
    assert isinstance(jd_refiner_agent, LlmAgent)


def test_jd_refiner_name() -> None:
    """Name is referenced by the coordinator's routing logic."""
    assert jd_refiner_agent.name == "jd_refiner"


def test_jd_refiner_model() -> None:
    """Model should resolve to a non-empty string (env-overridable)."""
    assert isinstance(jd_refiner_agent.model, str)
    assert jd_refiner_agent.model


def test_jd_refiner_uses_structured_output() -> None:
    """``output_schema`` must be set so ADK returns a typed object."""
    assert jd_refiner_agent.output_schema is RefinedJD


def test_jd_refiner_output_key() -> None:
    """Stored under a stable key so downstream agents can read it."""
    assert jd_refiner_agent.output_key == "refined_jd"


def test_refined_jd_schema_roundtrip() -> None:
    """A hand-built ``RefinedJD`` should validate without external calls."""
    payload = {
        "title": "Senior Python Engineer",
        "seniority": "senior",
        "experience_years_min": 6,
        "experience_years_max": 9,
        "location": "Bangalore, India",
        "employment_type": "full_time",
        "remote_policy": "hybrid",
        "required_skills": ["Python", "FastAPI", "PostgreSQL"],
        "preferred_skills": ["Kubernetes", "gRPC"],
        "qualifications": ["Bachelor's degree in CS or equivalent"],
        "responsibilities": ["Design and ship backend services"],
        "salary_range_lpa": (28.0, 42.0),
        "keywords_for_sourcing": ["Python", "FastAPI", "Microservices"],
    }
    jd = RefinedJD.model_validate(payload)
    assert jd.title == "Senior Python Engineer"
    assert jd.salary_range_lpa == (28.0, 42.0)
    assert "FastAPI" in jd.required_skills


@pytest.mark.skip(reason="needs Vertex AI credentials")
def test_jd_refiner_live_call_integration() -> None:
    """Integration smoke-test: a real refinement call against Gemini.

    Demonstrates the contract a live caller would use. Skipped by default
    so CI never hits the live API. Enable locally by removing the marker
    once ``GOOGLE_GENAI_USE_VERTEXAI=true`` and the standard Vertex AI
    credentials are present in the environment.
    """
    import asyncio

    from google.adk.runners import InMemoryRunner
    from google.genai import types

    runner = InMemoryRunner(agent=jd_refiner_agent, app_name="aanya_test")

    async def _run() -> RefinedJD:
        session = await runner.session_service.create_session(
            app_name="aanya_test", user_id="test_user"
        )
        message = types.Content(
            role="user",
            parts=[
                types.Part(
                    text="3yr Python developer in Bangalore, prefers FastAPI experience"
                )
            ],
        )
        last_text = ""
        async for event in runner.run_async(
            user_id="test_user", session_id=session.id, new_message=message
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        last_text = part.text
        return RefinedJD.model_validate_json(last_text)

    jd = asyncio.run(_run())
    assert jd.title
    assert jd.experience_years_min <= 3 <= jd.experience_years_max
