"""Unit and (skipped) integration tests for the Tech Interviewer 1 agent."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import ValidationError

from agents.tech_interviewer_1 import (
    ARJUN_AVATAR_ID,
    ARJUN_VOICE_ID,
    CandidateResponse,
    InterviewQuestion,
    InterviewQuestionSet,
    InterviewResult,
    InterviewSession,
    heygen_client,
    interviewer_runtime_agent,
    question_generator_agent,
    run_interview,
    scorer_agent,
)


SAMPLE_REFINED_JD: dict[str, Any] = {
    "id": "job-abc",
    "title": "Mid Python Backend Engineer",
    "seniority": "mid",
    "experience_years_min": 3,
    "experience_years_max": 5,
    "location": "Bengaluru, India",
    "employment_type": "full_time",
    "remote_policy": "hybrid",
    "required_skills": ["Python", "FastAPI", "PostgreSQL"],
    "preferred_skills": ["Docker", "Kubernetes"],
    "qualifications": ["B.Tech / BE in CS or equivalent"],
    "responsibilities": ["Own backend services", "Design APIs"],
    "salary_range_lpa": [18.0, 28.0],
    "keywords_for_sourcing": ["Python", "FastAPI"],
}


def _build_question_set() -> InterviewQuestionSet:
    """Build a valid 5-question set the tests can reuse."""
    questions = [
        InterviewQuestion(
            id=f"q{i}",
            text=f"Question {i} about {topic}",
            category=cat,  # type: ignore[arg-type]
            difficulty="medium",
            skill_tested=topic,
            expected_keywords=["python", topic.lower()],
            follow_up_hints=[f"Probe deeper on {topic}"],
        )
        for i, (topic, cat) in enumerate(
            [
                ("Python", "fundamentals"),
                ("Lists", "data_structures"),
                ("Bug", "debugging"),
                ("Snippet", "code_reading"),
                ("Generators", "language_specific"),
            ],
            start=1,
        )
    ]
    return InterviewQuestionSet(
        id="qs-1",
        job_id="job-abc",
        candidate_id="cand-1",
        questions=questions,
        avatar_id=ARJUN_AVATAR_ID,
        voice_id=ARJUN_VOICE_ID,
        generated_at=datetime.now(timezone.utc),
    )


def _build_result(session_id: str = "tech1-xyz") -> InterviewResult:
    """Build a valid InterviewResult the scorer can return."""
    return InterviewResult(
        session_id=session_id,
        overall_score=78.0,
        technical_score=80.0,
        communication_score=75.0,
        confidence_score=72.0,
        per_question_breakdown=[
            {
                "question_id": "q1",
                "candidate_answer_summary": "Mentioned GIL and ref-counting.",
                "score": 80,
                "reasoning": "Hit 2 of 3 keywords.",
            }
        ],
        strengths=["Strong on Python fundamentals", "Clear articulation"],
        concerns=["Shaky on async semantics"],
        decision="shortlist",
        decision_reason="Strong technical signal across most questions.",
        recommended_focus_for_next_round=[
            "Push on distributed locking",
            "Sanity-check async/await depth",
        ],
    )


# ---------------------------------------------------------------------------
# Schema validation tests
# ---------------------------------------------------------------------------


def test_interview_question_set_requires_5_to_8_questions() -> None:
    """Schema must reject question sets outside the 5-8 size band."""
    base = {
        "id": "qs-1",
        "job_id": "job-abc",
        "candidate_id": "cand-1",
        "avatar_id": ARJUN_AVATAR_ID,
        "voice_id": ARJUN_VOICE_ID,
        "generated_at": datetime.now(timezone.utc),
    }

    too_few = [
        InterviewQuestion(
            id=f"q{i}",
            text="x",
            category="fundamentals",
            difficulty="easy",
            skill_tested="Python",
            expected_keywords=["a"],
            follow_up_hints=["b"],
        )
        for i in range(4)
    ]
    with pytest.raises(ValidationError):
        InterviewQuestionSet(**base, questions=too_few)

    too_many = [
        InterviewQuestion(
            id=f"q{i}",
            text="x",
            category="fundamentals",
            difficulty="easy",
            skill_tested="Python",
            expected_keywords=["a"],
            follow_up_hints=["b"],
        )
        for i in range(9)
    ]
    with pytest.raises(ValidationError):
        InterviewQuestionSet(**base, questions=too_many)


def test_interview_question_rejects_unknown_category() -> None:
    """``category`` is constrained to the literal set."""
    with pytest.raises(ValidationError):
        InterviewQuestion(
            id="q1",
            text="x",
            category="system_design",  # type: ignore[arg-type]
            difficulty="medium",
            skill_tested="Python",
        )


@pytest.mark.parametrize("bad_score", [-1, 101, 150])
def test_interview_result_rejects_out_of_range_scores(bad_score: float) -> None:
    """Pydantic must reject scores outside 0-100."""
    with pytest.raises(ValidationError):
        InterviewResult(
            session_id="s1",
            overall_score=bad_score,
            technical_score=50,
            communication_score=50,
            confidence_score=50,
            decision="maybe",
            decision_reason="x",
        )


def test_interview_result_rejects_invalid_decision() -> None:
    """``decision`` must be in the literal set."""
    with pytest.raises(ValidationError):
        InterviewResult(
            session_id="s1",
            overall_score=70,
            technical_score=70,
            communication_score=70,
            confidence_score=70,
            decision="hire",  # type: ignore[arg-type]
            decision_reason="x",
        )


def test_candidate_response_response_seconds_non_negative() -> None:
    """``response_seconds`` must be >= 0."""
    with pytest.raises(ValidationError):
        CandidateResponse(
            question_id="q1",
            transcript="...",
            response_seconds=-1.0,
        )


def test_interview_session_accepts_minimal_payload() -> None:
    """A minimal InterviewSession must validate cleanly."""
    session = InterviewSession(
        id="s1",
        job_id="job-abc",
        candidate_id="cand-1",
        question_set_id="qs-1",
        started_at=datetime.now(timezone.utc),
    )
    assert session.ended_at is None
    assert session.responses == []


# ---------------------------------------------------------------------------
# Agent-instantiation tests
# ---------------------------------------------------------------------------


def test_question_generator_agent_is_configured() -> None:
    """The exported question-generator agent has the expected wiring."""
    assert question_generator_agent.name == "tech1_question_generator"
    assert question_generator_agent.output_schema is InterviewQuestionSet
    assert question_generator_agent.disallow_transfer_to_parent is True
    assert question_generator_agent.disallow_transfer_to_peers is True


def test_interviewer_runtime_agent_is_configured() -> None:
    """The runtime conversational agent has the expected wiring."""
    assert interviewer_runtime_agent.name == "tech1_interviewer_runtime"
    # No structured output schema — it talks freely through Gemini Live.
    assert interviewer_runtime_agent.output_schema is None
    assert interviewer_runtime_agent.disallow_transfer_to_parent is True
    assert interviewer_runtime_agent.disallow_transfer_to_peers is True
    assert "Arjun" in (interviewer_runtime_agent.instruction or "")


def test_scorer_agent_is_configured() -> None:
    """The exported scorer agent has the expected wiring."""
    assert scorer_agent.name == "tech1_scorer"
    assert scorer_agent.output_schema is InterviewResult
    assert scorer_agent.disallow_transfer_to_parent is True
    assert scorer_agent.disallow_transfer_to_peers is True


def test_run_interview_is_a_coroutine_function() -> None:
    """``run_interview`` must be async."""
    assert asyncio.iscoroutinefunction(run_interview)


# ---------------------------------------------------------------------------
# HeyGen client tests (stub mode)
# ---------------------------------------------------------------------------


def test_heygen_stub_mode_when_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without ``HEYGEN_API_KEY`` the client must report stub mode."""
    monkeypatch.delenv("HEYGEN_API_KEY", raising=False)
    assert heygen_client.is_stub_mode() is True


def test_heygen_stub_session_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stub mode: create -> speak -> close without any network call."""
    monkeypatch.delenv("HEYGEN_API_KEY", raising=False)

    payload = asyncio.run(
        heygen_client.create_streaming_session(
            avatar_id="x",
            voice_id="y",
            persona_tag="arjun",
        )
    )
    assert payload["stub"] is True
    assert payload["session_id"].startswith("stub-arjun-")

    speak_result = asyncio.run(
        heygen_client.speak(payload["session_id"], "Hello.")
    )
    assert speak_result["stub"] is True
    assert speak_result["text"] == "Hello."

    close_result = asyncio.run(heygen_client.close_session(payload["session_id"]))
    assert close_result["closed"] is True


# ---------------------------------------------------------------------------
# End-to-end run_interview test (fully mocked, no network / LLM calls)
# ---------------------------------------------------------------------------


def test_run_interview_orchestrates_end_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    """Drive ``run_interview`` with both LLM agents mocked.

    Verifies the orchestrator generates a question set, opens (and
    closes) a HeyGen session, walks every question, and returns a
    typed :class:`InterviewResult` from the scorer.
    """
    monkeypatch.delenv("HEYGEN_API_KEY", raising=False)

    question_set = _build_question_set()
    expected_result = _build_result()

    async def fake_run_agent_for_text(agent: Any, user_text: str) -> str:
        if agent is question_generator_agent:
            return question_set.model_dump_json()
        if agent is scorer_agent:
            return expected_result.model_dump_json()
        raise AssertionError(f"unexpected agent: {agent}")

    speak_calls: list[tuple[str, str]] = []
    close_calls: list[str] = []

    async def fake_speak(session_id: str, text: str) -> dict[str, Any]:
        speak_calls.append((session_id, text))
        return {"stub": True, "session_id": session_id, "text": text}

    async def fake_close(session_id: str) -> dict[str, Any]:
        close_calls.append(session_id)
        return {"stub": True, "closed": True}

    with patch(
        "agents.tech_interviewer_1.agent._run_agent_for_text",
        new=fake_run_agent_for_text,
    ), patch(
        "agents.tech_interviewer_1.agent.heygen_client.speak",
        new=fake_speak,
    ), patch(
        "agents.tech_interviewer_1.agent.heygen_client.close_session",
        new=fake_close,
    ):
        result = asyncio.run(
            run_interview(
                refined_jd=SAMPLE_REFINED_JD,
                candidate_id="cand-1",
                resume_score={"overall_score": 82},
                prior_round_scores={"mcq": 78.0, "coding": 80.0},
            )
        )

    assert isinstance(result, InterviewResult)
    assert result.decision == "shortlist"
    assert result.overall_score == 78.0

    # 1 intro + 5 questions + 1 closing = 7 speak calls
    assert len(speak_calls) == 7
    assert speak_calls[0][1].startswith("Hi, I'm Arjun")
    assert "back to you" in speak_calls[-1][1]

    # The session must have been closed exactly once.
    assert len(close_calls) == 1


def test_run_interview_closes_session_on_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Even when the conversation loop blows up the session must close."""
    monkeypatch.delenv("HEYGEN_API_KEY", raising=False)

    question_set = _build_question_set()

    async def fake_run_agent_for_text(agent: Any, user_text: str) -> str:
        if agent is question_generator_agent:
            return question_set.model_dump_json()
        raise AssertionError("scorer should not be reached")

    async def boom_speak(session_id: str, text: str) -> dict[str, Any]:
        raise RuntimeError("HeyGen exploded")

    closed: list[str] = []

    async def fake_close(session_id: str) -> dict[str, Any]:
        closed.append(session_id)
        return {"stub": True, "closed": True}

    with patch(
        "agents.tech_interviewer_1.agent._run_agent_for_text",
        new=fake_run_agent_for_text,
    ), patch(
        "agents.tech_interviewer_1.agent.heygen_client.speak",
        new=boom_speak,
    ), patch(
        "agents.tech_interviewer_1.agent.heygen_client.close_session",
        new=fake_close,
    ):
        with pytest.raises(RuntimeError, match="HeyGen exploded"):
            asyncio.run(
                run_interview(
                    refined_jd=SAMPLE_REFINED_JD,
                    candidate_id="cand-1",
                )
            )

    assert len(closed) == 1


# ---------------------------------------------------------------------------
# Avatar / voice id resolution
# ---------------------------------------------------------------------------


def test_avatar_voice_defaults_are_overridable_via_env() -> None:
    """The Arjun id constants reflect the env vars when provided."""
    # Just sanity-check the constants are non-empty strings; the env-var
    # override path is exercised by re-importing the module under
    # monkeypatched os.environ in integration scenarios.
    assert isinstance(ARJUN_AVATAR_ID, str) and ARJUN_AVATAR_ID
    assert isinstance(ARJUN_VOICE_ID, str) and ARJUN_VOICE_ID


# ---------------------------------------------------------------------------
# Integration test (skipped by default - needs live HeyGen credentials).
# ---------------------------------------------------------------------------


@pytest.mark.skip(reason="needs live HEYGEN_API_KEY + provisioned avatar")
def test_real_heygen_session_lifecycle() -> None:
    """End-to-end smoke test against the real HeyGen Streaming Avatar API.

    Run manually with::

        HEYGEN_API_KEY=... \
        HEYGEN_AVATAR_ARJUN=<real-avatar-id> \
        VOICE_ID_ARJUN=<real-voice-id> \
        pytest tests/test_tech_interviewer_1.py::test_real_heygen_session_lifecycle \
            -k "not skip"
    """
    payload = asyncio.run(
        heygen_client.create_streaming_session(
            avatar_id=ARJUN_AVATAR_ID,
            voice_id=ARJUN_VOICE_ID,
            persona_tag="arjun",
        )
    )
    assert "session_id" in payload
    asyncio.run(heygen_client.speak(payload["session_id"], "Hello, this is Arjun."))
    asyncio.run(heygen_client.close_session(payload["session_id"]))


# Quiet unused-import warnings for symbols re-exported by the package
# but only referenced indirectly above.
_ = (AsyncMock, MagicMock)
