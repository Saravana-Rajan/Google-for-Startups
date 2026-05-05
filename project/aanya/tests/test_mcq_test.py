"""Unit and (skipped) integration tests for the MCQ Test Engine."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import ValidationError

from agents.mcq_test import (
    MCQQuestion,
    MCQResponse,
    MCQResult,
    MCQTest,
    generate_mcq_test,
    grade_mcq,
    mcq_test_agent,
)
from agents.mcq_test.schemas import MCQDifficulty

SAMPLE_REFINED_JD: dict[str, Any] = {
    "title": "Senior Backend Engineer (Python)",
    "seniority": "senior",
    "experience_years_min": 6,
    "experience_years_max": 9,
    "location": "Bengaluru, India",
    "employment_type": "full_time",
    "remote_policy": "hybrid",
    "required_skills": ["Python", "FastAPI", "PostgreSQL"],
    "preferred_skills": ["Docker", "Kubernetes"],
    "qualifications": ["B.Tech / BE in CS or equivalent"],
    "responsibilities": ["Own backend services end-to-end"],
    "salary_range_lpa": [28.0, 45.0],
    "keywords_for_sourcing": ["Python", "FastAPI"],
}


def _q(
    qid: str,
    correct: int,
    *,
    difficulty: MCQDifficulty = "medium",
    skill: str | None = "Python",
) -> MCQQuestion:
    """Build a minimal valid :class:`MCQQuestion` for tests."""
    return MCQQuestion(
        id=qid,
        stem=f"Question {qid}?",
        options=["Option A", "Option B", "Option C", "Option D"],
        correct_answer_index=correct,
        difficulty=difficulty,
        category="technical_python" if skill else "aptitude_logic",
        skill_tested=skill,
        explanation=f"Option {chr(ord('A') + correct)} is correct.",
    )


def _make_test(num: int = 3, *, test_id: str = "test-1", job_id: str = "job-1") -> MCQTest:
    """Build a small but fully valid :class:`MCQTest` for grader tests."""
    questions = [_q(f"q_{i:03d}", correct=i % 4) for i in range(1, num + 1)]
    return MCQTest(
        id=test_id,
        job_id=job_id,
        questions=questions,
        total_marks=num,
        time_limit_minutes=30,
        generated_at=datetime(2026, 5, 5, 10, 0, tzinfo=timezone.utc),
        generation_seed={"title": "x", "seniority": "senior"},
    )


# ---------------------------------------------------------------------------
# Schema-level unit tests
# ---------------------------------------------------------------------------


def test_mcq_question_validates_well_formed_payload() -> None:
    """A well-formed question should validate cleanly."""
    q = _q("q_001", correct=2, difficulty="hard", skill="FastAPI")
    assert q.id == "q_001"
    assert q.correct_answer_index == 2
    assert q.difficulty == "hard"
    assert q.skill_tested == "FastAPI"
    assert len(q.options) == 4


@pytest.mark.parametrize("bad_index", [-1, 4, 7])
def test_mcq_question_rejects_out_of_range_correct_index(bad_index: int) -> None:
    """``correct_answer_index`` must be in ``[0, 3]``."""
    with pytest.raises(ValidationError):
        MCQQuestion(
            id="q_001",
            stem="?",
            options=["a", "b", "c", "d"],
            correct_answer_index=bad_index,
            difficulty="easy",
            category="technical_python",
            explanation="x",
        )


@pytest.mark.parametrize("bad_options", [["a", "b", "c"], ["a", "b", "c", "d", "e"], []])
def test_mcq_question_rejects_wrong_option_count(bad_options: list[str]) -> None:
    """Exactly four options are required."""
    with pytest.raises(ValidationError):
        MCQQuestion(
            id="q_001",
            stem="?",
            options=bad_options,
            correct_answer_index=0,
            difficulty="easy",
            category="technical_python",
            explanation="x",
        )


def test_mcq_question_rejects_blank_options() -> None:
    """Whitespace-only options are not allowed."""
    with pytest.raises(ValidationError):
        MCQQuestion(
            id="q_001",
            stem="?",
            options=["a", " ", "c", "d"],
            correct_answer_index=0,
            difficulty="easy",
            category="technical_python",
            explanation="x",
        )


def test_mcq_test_total_marks_must_match_question_count() -> None:
    """``total_marks`` is enforced equal to ``len(questions)``."""
    with pytest.raises(ValidationError):
        MCQTest(
            id="t1",
            job_id="j1",
            questions=[_q("q_001", 0)],
            total_marks=5,  # wrong
            generated_at=datetime.now(tz=timezone.utc),
        )


def test_mcq_test_rejects_duplicate_question_ids() -> None:
    """Question ids must be unique within a test."""
    with pytest.raises(ValidationError):
        MCQTest(
            id="t1",
            job_id="j1",
            questions=[_q("q_001", 0), _q("q_001", 1)],
            total_marks=2,
            generated_at=datetime.now(tz=timezone.utc),
        )


def test_mcq_test_rejects_empty_question_list() -> None:
    """A test must contain at least one question."""
    with pytest.raises(ValidationError):
        MCQTest(
            id="t1",
            job_id="j1",
            questions=[],
            total_marks=0,
            generated_at=datetime.now(tz=timezone.utc),
        )


def test_mcq_response_rejects_out_of_range_answer_index() -> None:
    """Answer indices must be in ``[0, 3]``."""
    now = datetime.now(tz=timezone.utc)
    with pytest.raises(ValidationError):
        MCQResponse(
            test_id="t1",
            candidate_id="c1",
            answers={"q_001": 7},
            started_at=now,
            submitted_at=now,
            time_spent_seconds=10,
        )


def test_mcq_response_rejects_submission_before_start() -> None:
    """``submitted_at`` cannot precede ``started_at``."""
    started = datetime.now(tz=timezone.utc)
    with pytest.raises(ValidationError):
        MCQResponse(
            test_id="t1",
            candidate_id="c1",
            answers={},
            started_at=started,
            submitted_at=started - timedelta(minutes=1),
            time_spent_seconds=10,
        )


# ---------------------------------------------------------------------------
# Grader unit tests (pure function, no AI)
# ---------------------------------------------------------------------------


def _response_for(test: MCQTest, answers: dict[str, int]) -> MCQResponse:
    """Build an :class:`MCQResponse` against ``test`` with the given answers."""
    started = datetime(2026, 5, 5, 10, 5, tzinfo=timezone.utc)
    submitted = started + timedelta(minutes=20)
    return MCQResponse(
        test_id=test.id,
        candidate_id="cand-1",
        answers=answers,
        started_at=started,
        submitted_at=submitted,
        time_spent_seconds=1200,
    )


def test_grade_perfect_score_yields_shortlist() -> None:
    """All-correct answers -> 100%, passed, shortlist."""
    test = _make_test(num=4)
    answers = {q.id: q.correct_answer_index for q in test.questions}
    result = grade_mcq(test, _response_for(test, answers))

    assert isinstance(result, MCQResult)
    assert result.score == 100.0
    assert result.correct_count == 4
    assert result.incorrect_count == 0
    assert result.unanswered_count == 0
    assert result.passed is True
    assert result.decision == "shortlist"
    assert "100" in result.decision_reason


def test_grade_partial_score_yields_maybe() -> None:
    """3/5 = 60% -> passed, maybe."""
    test = _make_test(num=5)
    answers = {q.id: q.correct_answer_index for q in test.questions[:3]}
    # Add two wrong answers so all 5 questions are answered.
    for q in test.questions[3:]:
        answers[q.id] = (q.correct_answer_index + 1) % 4

    result = grade_mcq(test, _response_for(test, answers))

    assert result.correct_count == 3
    assert result.incorrect_count == 2
    assert result.unanswered_count == 0
    assert result.score == 60.0
    assert result.passed is True
    assert result.decision == "maybe"


def test_grade_low_score_yields_reject() -> None:
    """1/4 = 25% -> failed, reject."""
    test = _make_test(num=4)
    only_one = test.questions[0]
    answers = {only_one.id: only_one.correct_answer_index}

    result = grade_mcq(test, _response_for(test, answers))

    assert result.correct_count == 1
    assert result.incorrect_count == 0
    assert result.unanswered_count == 3
    assert result.score == 25.0
    assert result.passed is False
    assert result.decision == "reject"
    assert "rejected" in result.decision_reason


def test_grade_unanswered_questions_count_separately() -> None:
    """Missing answer keys are counted as ``unanswered``, not incorrect."""
    test = _make_test(num=4)
    q1, _q2, q3, _q4 = test.questions
    answers = {
        q1.id: q1.correct_answer_index,                 # correct
        q3.id: (q3.correct_answer_index + 1) % 4,       # wrong
        # q2 and q4 deliberately omitted -> unanswered
    }
    result = grade_mcq(test, _response_for(test, answers))

    assert result.correct_count == 1
    assert result.incorrect_count == 1
    assert result.unanswered_count == 2


def test_grade_breakdown_has_one_entry_per_question() -> None:
    """``per_question_breakdown`` mirrors the test 1:1 in test order."""
    test = _make_test(num=3)
    answers = {test.questions[0].id: test.questions[0].correct_answer_index}
    result = grade_mcq(test, _response_for(test, answers))

    assert len(result.per_question_breakdown) == 3
    assert [row["question_id"] for row in result.per_question_breakdown] == [
        q.id for q in test.questions
    ]
    assert result.per_question_breakdown[0]["correct"] is True
    assert result.per_question_breakdown[1]["candidate_answer"] is None


def test_grade_custom_pass_threshold_changes_passed_flag() -> None:
    """A higher ``pass_threshold`` flips ``passed`` without changing ``decision``."""
    test = _make_test(num=4)
    answers = {q.id: q.correct_answer_index for q in test.questions[:3]}  # 75%
    answers[test.questions[3].id] = (test.questions[3].correct_answer_index + 1) % 4

    relaxed = grade_mcq(test, _response_for(test, answers), pass_threshold=60.0)
    strict = grade_mcq(test, _response_for(test, answers), pass_threshold=80.0)

    assert relaxed.score == 75.0
    assert relaxed.passed is True
    assert strict.passed is False
    # Decision bucket is independent of the pass_threshold knob.
    assert relaxed.decision == strict.decision == "maybe"


def test_grade_rejects_mismatched_test_id() -> None:
    """Grader refuses to score a response against the wrong test."""
    test = _make_test(num=2, test_id="real-test")
    response = _response_for(test, {})
    response = MCQResponse(
        test_id="other-test",
        candidate_id=response.candidate_id,
        answers={},
        started_at=response.started_at,
        submitted_at=response.submitted_at,
        time_spent_seconds=response.time_spent_seconds,
    )
    with pytest.raises(ValueError, match="does not match"):
        grade_mcq(test, response)


# ---------------------------------------------------------------------------
# Agent-instantiation unit tests
# ---------------------------------------------------------------------------


def test_mcq_test_agent_is_configured() -> None:
    """The exported ADK agent has the expected wiring."""
    assert mcq_test_agent.name == "mcq_test_agent"
    assert isinstance(mcq_test_agent.model, str)
    assert mcq_test_agent.model
    assert mcq_test_agent.output_schema is MCQTest
    # Critical for output_schema agents per ADK.
    assert mcq_test_agent.disallow_transfer_to_parent is True
    assert mcq_test_agent.disallow_transfer_to_peers is True
    # Sanity: the system prompt mentions the question mix; otherwise the
    # wrong constant got wired up.
    assert "70%" in (mcq_test_agent.instruction or "")
    assert "TECHNICAL" in (mcq_test_agent.instruction or "")


def test_generate_mcq_test_is_a_coroutine_function() -> None:
    """``generate_mcq_test`` must be an async function so callers can await."""
    assert asyncio.iscoroutinefunction(generate_mcq_test)


def test_build_user_message_attaches_jd_and_bookkeeping() -> None:
    """Internal helper packs the JD + bookkeeping into a single text part."""
    from agents.mcq_test.agent import _build_user_message

    msg = _build_user_message(
        SAMPLE_REFINED_JD,
        test_id="t-xyz",
        job_id="j-abc",
        num_questions=10,
        time_limit_minutes=20,
        generated_at=datetime(2026, 5, 5, 10, 0, tzinfo=timezone.utc),
    )

    assert msg.role == "user"
    assert len(msg.parts) == 1
    text = msg.parts[0].text
    assert text is not None
    assert "t-xyz" in text
    assert "j-abc" in text
    # JD content shows up too -- the prompt templating must not drop it.
    assert SAMPLE_REFINED_JD["title"] in text
    payload = json.loads(text.split("\n\n")[1])
    assert payload["num_questions"] == 10
    assert payload["time_limit_minutes"] == 20


def test_generate_mcq_test_invokes_runner_without_live_call() -> None:
    """Drive ``generate_mcq_test`` end-to-end with the Runner mocked.

    Proves the helper instantiates correctly, builds the user message,
    parses the agent's final response, and returns a typed
    :class:`MCQTest` -- all without a real Gemini call.
    """

    fake_test = _make_test(num=2, test_id="t-mock", job_id="j-mock")
    final_event = MagicMock()
    final_event.is_final_response.return_value = True
    final_part = MagicMock()
    final_part.text = fake_test.model_dump_json()
    final_part.thought = False
    final_event.content = MagicMock(parts=[final_part])

    async def fake_run_async(**_kwargs):  # noqa: ANN003 - test stub
        yield final_event

    with patch(
        "agents.mcq_test.agent.Runner"
    ) as mock_runner_cls, patch(
        "agents.mcq_test.agent.InMemorySessionService"
    ) as mock_session_cls:
        mock_session = MagicMock(id="sess-1")
        mock_session_service = MagicMock()
        mock_session_service.create_session = AsyncMock(return_value=mock_session)
        mock_session_cls.return_value = mock_session_service

        mock_runner = MagicMock()
        mock_runner.run_async = fake_run_async
        mock_runner_cls.return_value = mock_runner

        result = asyncio.run(
            generate_mcq_test(
                refined_jd=SAMPLE_REFINED_JD,
                num_questions=2,
                time_limit_minutes=20,
                test_id="t-mock",
                job_id="j-mock",
            ),
        )

    assert isinstance(result, MCQTest)
    assert result.id == "t-mock"
    assert result.job_id == "j-mock"
    assert len(result.questions) == 2

    mock_runner_cls.assert_called_once()
    _, kwargs = mock_runner_cls.call_args
    assert kwargs["agent"] is mcq_test_agent


def test_generate_mcq_test_raises_when_agent_returns_no_text() -> None:
    """An empty event stream surfaces as a clean ``RuntimeError``."""

    async def empty_stream(**_kwargs):  # noqa: ANN003 - test stub
        if False:
            yield  # pragma: no cover - generator with no yields

    with patch(
        "agents.mcq_test.agent.Runner"
    ) as mock_runner_cls, patch(
        "agents.mcq_test.agent.InMemorySessionService"
    ) as mock_session_cls:
        mock_session = MagicMock(id="sess-1")
        mock_session_service = MagicMock()
        mock_session_service.create_session = AsyncMock(return_value=mock_session)
        mock_session_cls.return_value = mock_session_service

        mock_runner = MagicMock()
        mock_runner.run_async = empty_stream
        mock_runner_cls.return_value = mock_runner

        with pytest.raises(RuntimeError, match="no final text response"):
            asyncio.run(generate_mcq_test(SAMPLE_REFINED_JD, num_questions=1))


# ---------------------------------------------------------------------------
# Integration test (skipped by default; needs Vertex AI credentials).
# ---------------------------------------------------------------------------


@pytest.mark.skip(reason="needs Vertex AI credentials")
def test_generate_real_mcq_test_against_jd() -> None:
    """End-to-end smoke test against the live Vertex AI Gemini endpoint.

    Run manually with::

        GOOGLE_GENAI_USE_VERTEXAI=true \\
        GOOGLE_CLOUD_PROJECT=gemini-enterprise-475109 \\
        GOOGLE_CLOUD_LOCATION=us-central1 \\
        pytest tests/test_mcq_test.py::test_generate_real_mcq_test_against_jd \\
            -k "not skip"
    """

    test = asyncio.run(
        generate_mcq_test(
            refined_jd=SAMPLE_REFINED_JD,
            num_questions=10,
            time_limit_minutes=15,
        ),
    )
    assert isinstance(test, MCQTest)
    assert len(test.questions) == 10
    assert all(len(q.options) == 4 for q in test.questions)
    assert all(0 <= q.correct_answer_index <= 3 for q in test.questions)
