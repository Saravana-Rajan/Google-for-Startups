"""Unit and (skipped) integration tests for Tech Interviewer 2 (Vikram).

Three buckets:

* Schema-level tests: shape, literals, range checks on the Pydantic models.
* Agent-instantiation tests: the three ADK leaf agents (question generator,
  runtime, scorer) are wired with the right prompts, schemas, and ADK leaf
  flags.
* Mocked end-to-end test: drives :func:`run_interview` with the ADK Runner,
  the HeyGen client, and the env all stubbed out -- proves the orchestration
  helper holds together without making any real network calls.
* Skipped integration test: smoke against the live HeyGen API + Vertex AI,
  enabled by removing the ``skip`` marker and supplying credentials.
"""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from google.adk.agents import LlmAgent
from pydantic import ValidationError

from agents.tech_interviewer_2 import (
    HeyGenClient,
    HeyGenClientError,
    HeyGenSession,
    InterviewQuestion,
    InterviewQuestionSet,
    InterviewResult,
    InterviewTranscript,
    InterviewTurn,
    PerQuestionScore,
    interviewer_runtime_agent,
    question_generator_agent,
    run_interview,
    scorer_agent,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_REFINED_JD: dict[str, Any] = {
    "title": "Senior Backend Engineer (Python)",
    "seniority": "senior",
    "location": "Bengaluru, India",
    "required_skills": ["Python", "PostgreSQL", "Kafka", "AWS"],
    "preferred_skills": ["Kubernetes", "Redis"],
    "responsibilities": ["Own backend services", "Design APIs"],
    "salary_range_lpa": [40, 60],
}

SAMPLE_RESUME_SCORE: dict[str, Any] = {
    "overall_score": 82,
    "recommendation": "shortlist",
}

SAMPLE_PRIOR_ROUND_SCORES: dict[str, Any] = {
    "round_3_coding": {"overall_score": 78, "recommendation": "hire"},
}


def _make_question(
    qid: str = "q1",
    category: str = "system_design",
    difficulty: str = "medium",
) -> InterviewQuestion:
    """Helper to build a valid InterviewQuestion for tests."""
    return InterviewQuestion(
        question_id=qid,
        category=category,  # type: ignore[arg-type]
        prompt="Design a URL shortener.",
        difficulty=difficulty,  # type: ignore[arg-type]
        time_minutes_target=20,
        expected_topics=["key generation", "cache layer", "DB choice"],
        follow_ups=["Why base62 and not UUID?", "What about hot keys?"],
        whiteboard_required=True,
    )


def _make_question_set() -> InterviewQuestionSet:
    return InterviewQuestionSet(
        seniority="senior",
        questions=[_make_question(f"q{i}") for i in range(1, 6)],
        total_minutes_target=60,
    )


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------


def test_interview_question_accepts_all_categories() -> None:
    """Every category in the literal union must validate."""
    for category in [
        "system_design",
        "scalability",
        "trade_offs",
        "database_design",
        "api_design",
        "distributed_systems",
    ]:
        q = _make_question(category=category)
        assert q.category == category


def test_interview_question_rejects_unknown_category() -> None:
    """Unknown category must be rejected by the literal union."""
    with pytest.raises(ValidationError):
        InterviewQuestion(
            question_id="q1",
            category="dynamic_programming",  # type: ignore[arg-type]
            prompt="x",
            difficulty="medium",
            time_minutes_target=10,
            expected_topics=["a"],
            follow_ups=["b"],
        )


def test_interview_question_whiteboard_required_defaults_true() -> None:
    """``whiteboard_required`` defaults to True (system-design heavy)."""
    q = InterviewQuestion(
        question_id="q1",
        category="system_design",
        prompt="x",
        difficulty="medium",
        time_minutes_target=10,
        expected_topics=["a"],
        follow_ups=["b"],
    )
    assert q.whiteboard_required is True


def test_interview_question_whiteboard_can_be_false() -> None:
    """A pure trade-off question may set whiteboard_required=False."""
    q = _make_question(category="trade_offs")
    q2 = q.model_copy(update={"whiteboard_required": False})
    assert q2.whiteboard_required is False


def test_interview_question_set_pins_persona_to_vikram() -> None:
    """``persona_name`` is a literal: only 'Vikram' is allowed."""
    qs = _make_question_set()
    assert qs.persona_name == "Vikram"
    assert qs.round_name == "round_4_system_design"


def test_interview_question_set_rejects_wrong_persona() -> None:
    """Other persona names (e.g. Arjun) must be rejected."""
    with pytest.raises(ValidationError):
        InterviewQuestionSet(
            persona_name="Arjun",  # type: ignore[arg-type]
            seniority="senior",
            questions=[_make_question()],
            total_minutes_target=20,
        )


def test_interview_question_set_enforces_min_questions() -> None:
    """Question set must contain at least 4 questions."""
    with pytest.raises(ValidationError):
        InterviewQuestionSet(
            seniority="senior",
            questions=[_make_question("q1"), _make_question("q2")],
            total_minutes_target=20,
        )


def test_interview_question_set_enforces_max_questions() -> None:
    """Question set capped at 6 questions."""
    with pytest.raises(ValidationError):
        InterviewQuestionSet(
            seniority="senior",
            questions=[_make_question(f"q{i}") for i in range(1, 8)],
            total_minutes_target=80,
        )


def test_interview_result_accepts_well_formed_payload() -> None:
    """A well-formed InterviewResult validates cleanly."""
    result = InterviewResult(
        candidate_id="cand-1",
        overall_score=82,
        technical_depth_score=85,
        communication_score=80,
        trade_off_awareness_score=78,
        ambiguity_handling_score=85,
        per_question_scores=[
            PerQuestionScore(
                question_id="q1",
                score=82,
                topics_covered=["key generation", "cache layer"],
                notes="Solid on the write path; weaker on hot-key handling.",
            ),
        ],
        strengths=["Asked clarifying questions", "Picked DB with reasoning"],
        concerns=["Hand-waved on caching"],
        recommendation="hire",
        summary="Strong senior with depth; some trade-off gaps.",
    )
    assert result.persona_name == "Vikram"
    assert result.round_name == "round_4_system_design"
    assert result.recommendation == "hire"


@pytest.mark.parametrize("bad_score", [-1, 101, 250])
def test_interview_result_rejects_out_of_range_scores(bad_score: int) -> None:
    """Sub-scores must stay in [0, 100]."""
    with pytest.raises(ValidationError):
        InterviewResult(
            candidate_id="cand-1",
            overall_score=bad_score,
            technical_depth_score=50,
            communication_score=50,
            trade_off_awareness_score=50,
            ambiguity_handling_score=50,
            per_question_scores=[],
            strengths=[],
            concerns=[],
            recommendation="hire",
            summary="x",
        )


def test_interview_result_rejects_invalid_recommendation() -> None:
    """Recommendation must come from the literal set."""
    with pytest.raises(ValidationError):
        InterviewResult(
            candidate_id="cand-1",
            overall_score=80,
            technical_depth_score=80,
            communication_score=80,
            trade_off_awareness_score=80,
            ambiguity_handling_score=80,
            per_question_scores=[],
            strengths=[],
            concerns=[],
            recommendation="maybe",  # type: ignore[arg-type]
            summary="x",
        )


def test_interview_turn_speaker_literals() -> None:
    """InterviewTurn.speaker must be 'vikram' or 'candidate'."""
    InterviewTurn(question_id="q1", speaker="vikram", text="x", elapsed_seconds=0.0)
    InterviewTurn(question_id="q1", speaker="candidate", text="y", elapsed_seconds=10.0)
    with pytest.raises(ValidationError):
        InterviewTurn(
            question_id="q1",
            speaker="arjun",  # type: ignore[arg-type]
            text="x",
            elapsed_seconds=0.0,
        )


# ---------------------------------------------------------------------------
# Agent-instantiation tests
# ---------------------------------------------------------------------------


def test_question_generator_agent_is_configured() -> None:
    """Question generator wired correctly as an ADK leaf."""
    assert isinstance(question_generator_agent, LlmAgent)
    assert question_generator_agent.name == "tech_interviewer_2_question_generator"
    assert question_generator_agent.output_schema is InterviewQuestionSet
    assert question_generator_agent.disallow_transfer_to_parent is True
    assert question_generator_agent.disallow_transfer_to_peers is True
    # Sanity: prompt mentions Vikram and the round.
    assert "Vikram" in (question_generator_agent.instruction or "")


def test_interviewer_runtime_agent_is_configured() -> None:
    """Live runtime agent wired correctly as an ADK leaf."""
    assert isinstance(interviewer_runtime_agent, LlmAgent)
    assert interviewer_runtime_agent.name == "tech_interviewer_2_runtime"
    assert interviewer_runtime_agent.output_schema is InterviewTurn
    assert interviewer_runtime_agent.disallow_transfer_to_parent is True
    assert interviewer_runtime_agent.disallow_transfer_to_peers is True
    assert "Vikram" in (interviewer_runtime_agent.instruction or "")


def test_scorer_agent_is_configured() -> None:
    """Scorer wired correctly as an ADK leaf."""
    assert isinstance(scorer_agent, LlmAgent)
    assert scorer_agent.name == "tech_interviewer_2_scorer"
    assert scorer_agent.output_schema is InterviewResult
    assert scorer_agent.disallow_transfer_to_parent is True
    assert scorer_agent.disallow_transfer_to_peers is True
    # Sanity: prompt mentions the four scoring dimensions.
    instruction = scorer_agent.instruction or ""
    for dim in [
        "technical_depth_score",
        "communication_score",
        "trade_off_awareness_score",
        "ambiguity_handling_score",
    ]:
        assert dim in instruction


def test_run_interview_is_a_coroutine_function() -> None:
    """``run_interview`` must be awaitable."""
    assert asyncio.iscoroutinefunction(run_interview)


# ---------------------------------------------------------------------------
# Mocked end-to-end test for run_interview
# ---------------------------------------------------------------------------


def _build_event_with_text(text: str) -> MagicMock:
    """Build a mock ADK event whose final response is ``text``."""
    event = MagicMock()
    event.is_final_response.return_value = True
    part = MagicMock()
    part.text = text
    part.thought = False
    event.content = MagicMock(parts=[part])
    return event


def test_run_interview_mocked_end_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    """Drive ``run_interview`` end-to-end with ADK + HeyGen mocked.

    Verifies that:
      * the question generator runs first,
      * its output is wrapped into a transcript,
      * the scorer runs on that transcript,
      * the final return value is a typed :class:`InterviewResult`.
    """
    # Ensure the HeyGen branch is skipped (no key in the env).
    monkeypatch.delenv("HEYGEN_API_KEY", raising=False)

    fake_question_set = _make_question_set()
    fake_result = InterviewResult(
        candidate_id="cand-1",
        overall_score=80,
        technical_depth_score=82,
        communication_score=78,
        trade_off_awareness_score=80,
        ambiguity_handling_score=80,
        per_question_scores=[
            PerQuestionScore(
                question_id="q1",
                score=80,
                topics_covered=["key generation"],
                notes="Solid.",
            ),
        ],
        strengths=["Clear structure"],
        concerns=[],
        recommendation="hire",
        summary="Strong senior.",
    )

    # The scorer agent runs second; its model_dump_json() is what the
    # mocked Runner should yield. The question generator runs first; its
    # output is the InterviewQuestionSet's JSON. We dispatch on the
    # ``agent`` kwarg passed to Runner(...).
    qs_json = fake_question_set.model_dump_json()
    result_json = fake_result.model_dump_json()

    yielded_text_by_agent: dict[str, str] = {
        question_generator_agent.name: qs_json,
        scorer_agent.name: result_json,
    }

    def make_run_async_for(text: str):
        async def fake_run_async(**_kwargs):  # noqa: ANN003 - test stub
            yield _build_event_with_text(text)

        return fake_run_async

    def runner_factory(*, agent, **_kwargs):  # noqa: ANN001
        text = yielded_text_by_agent[agent.name]
        runner = MagicMock()
        runner.run_async = make_run_async_for(text)
        return runner

    with patch(
        "agents.tech_interviewer_2.agent.Runner",
        side_effect=runner_factory,
    ) as mock_runner_cls, patch(
        "agents.tech_interviewer_2.agent.InMemorySessionService"
    ) as mock_session_cls:
        mock_session = MagicMock(id="sess-1")
        mock_session_service = MagicMock()
        mock_session_service.create_session = AsyncMock(return_value=mock_session)
        mock_session_cls.return_value = mock_session_service

        result = asyncio.run(
            run_interview(
                refined_jd=SAMPLE_REFINED_JD,
                candidate_id="cand-1",
                resume_score=SAMPLE_RESUME_SCORE,
                prior_round_scores=SAMPLE_PRIOR_ROUND_SCORES,
            )
        )

    assert isinstance(result, InterviewResult)
    assert result.persona_name == "Vikram"
    assert result.round_name == "round_4_system_design"
    assert result.recommendation == "hire"
    # Both leaf agents should have been driven once.
    assert mock_runner_cls.call_count == 2
    invoked_agents = [call.kwargs["agent"].name for call in mock_runner_cls.call_args_list]
    assert invoked_agents == [
        question_generator_agent.name,
        scorer_agent.name,
    ]


def test_heygen_client_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Constructing :class:`HeyGenClient` without a key must raise."""
    monkeypatch.delenv("HEYGEN_API_KEY", raising=False)
    with pytest.raises(HeyGenClientError):
        HeyGenClient()


def test_heygen_session_dataclass_is_frozen() -> None:
    """:class:`HeyGenSession` is a frozen dataclass; mutation raises."""
    session = HeyGenSession(
        session_id="s-1",
        avatar_id="Wayne_20240711",
        voice_id="male_low_pitch_indian",
        sdp_offer=None,
        ice_servers=[],
    )
    with pytest.raises(Exception):  # FrozenInstanceError subclass of Exception
        session.session_id = "s-2"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Skipped real-HeyGen integration test
# ---------------------------------------------------------------------------


@pytest.mark.skip(reason="needs HEYGEN_API_KEY and Vertex AI credentials")
def test_run_interview_against_live_heygen() -> None:
    """End-to-end smoke test against the live HeyGen + Vertex AI stack.

    Run manually with::

        HEYGEN_API_KEY=... \\
        GOOGLE_GENAI_USE_VERTEXAI=true \\
        GOOGLE_CLOUD_PROJECT=gemini-enterprise-475109 \\
        GOOGLE_CLOUD_LOCATION=us-central1 \\
        pytest tests/test_tech_interviewer_2.py::test_run_interview_against_live_heygen \\
            -k "not skip"
    """
    result = asyncio.run(
        run_interview(
            refined_jd=SAMPLE_REFINED_JD,
            candidate_id="cand-live-1",
            resume_score=SAMPLE_RESUME_SCORE,
            prior_round_scores=SAMPLE_PRIOR_ROUND_SCORES,
        )
    )
    assert isinstance(result, InterviewResult)
    assert result.persona_name == "Vikram"
    assert result.round_name == "round_4_system_design"
    assert 0 <= result.overall_score <= 100
