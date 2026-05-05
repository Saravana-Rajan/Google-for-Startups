"""Unit and (skipped) integration tests for the HR Negotiator (Ananya)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import ValidationError

from agents.hr_negotiator import (
    BehavioralQuestion,
    BehavioralQuestionSet,
    BehavioralResponse,
    HRResult,
    HRSession,
    SalaryNegotiation,
    behavioral_generator_agent,
    is_stub_mode,
    negotiate_salary,
    negotiator_agent,
    run_hr_round,
    scorer_agent,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_REFINED_JD: dict[str, Any] = {
    "title": "Senior Backend Engineer (Python)",
    "seniority": "senior",
    "experience_years_min": 5,
    "experience_years_max": 8,
    "location": "Bengaluru, India",
    "employment_type": "full_time",
    "remote_policy": "hybrid",
    "required_skills": ["Python", "FastAPI", "PostgreSQL"],
    "preferred_skills": ["Docker", "Kubernetes"],
    "qualifications": ["B.Tech in CS or equivalent"],
    "responsibilities": ["Own backend services end-to-end"],
    "salary_range_lpa": [28.0, 45.0],
    "keywords_for_sourcing": ["FastAPI", "Python 3.11"],
}


def _make_question(qid: str = "q1", category: str = "leadership") -> BehavioralQuestion:
    return BehavioralQuestion(
        id=qid,
        text=f"Tell me about a time you {category}.",
        category=category,  # type: ignore[arg-type]
        expected_themes=["ownership", "concrete_outcome"],
    )


def _make_question_set() -> BehavioralQuestionSet:
    return BehavioralQuestionSet(
        id="hrqs-1",
        job_id="job-1",
        candidate_id="cand-1",
        questions=[
            _make_question("q1", "leadership"),
            _make_question("q2", "conflict"),
            _make_question("q3", "initiative"),
            _make_question("q4", "collaboration"),
        ],
        avatar_id="Anna_public_3_20240108",
        voice_id="female_warm_indian",
        generated_at=datetime.now(tz=timezone.utc),
    )


def _make_negotiation(
    round_no: int = 1,
    ask: float = 30.0,
    offer: float = 30.0,
    agreed: bool = True,
    reason: str = "ok",
) -> SalaryNegotiation:
    return SalaryNegotiation(
        round_no=round_no,
        candidate_ask_lpa=ask,
        ananya_offer_lpa=offer,
        agreed=agreed,
        reason_given=reason,
    )


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------


def test_behavioral_question_minimal_fields() -> None:
    q = _make_question()
    assert q.id == "q1"
    assert q.category == "leadership"
    assert "ownership" in q.expected_themes


def test_behavioral_question_set_min_length_enforced() -> None:
    """Schema requires 4-6 questions per set."""
    with pytest.raises(ValidationError):
        BehavioralQuestionSet(
            id="hrqs-too-small",
            job_id="job-1",
            candidate_id="cand-1",
            questions=[_make_question("q1")],  # only 1 -> below min_length=4
            avatar_id="x",
            voice_id="y",
            generated_at=datetime.now(tz=timezone.utc),
        )


def test_behavioral_question_set_max_length_enforced() -> None:
    with pytest.raises(ValidationError):
        BehavioralQuestionSet(
            id="hrqs-too-big",
            job_id="job-1",
            candidate_id="cand-1",
            questions=[_make_question(f"q{i}") for i in range(7)],
            avatar_id="x",
            voice_id="y",
            generated_at=datetime.now(tz=timezone.utc),
        )


def test_behavioral_question_set_round_trips_json() -> None:
    qs = _make_question_set()
    parsed = BehavioralQuestionSet.model_validate_json(qs.model_dump_json())
    assert parsed.id == qs.id
    assert len(parsed.questions) == 4
    assert parsed.persona_name == "Ananya"


def test_behavioral_response_rejects_negative_seconds() -> None:
    with pytest.raises(ValidationError):
        BehavioralResponse(
            question_id="q1",
            transcript="x",
            response_seconds=-1.0,
        )


def test_salary_negotiation_round_no_bounds() -> None:
    with pytest.raises(ValidationError):
        SalaryNegotiation(
            round_no=0,  # below ge=1
            candidate_ask_lpa=30.0,
            ananya_offer_lpa=30.0,
            reason_given="x",
        )


def test_hr_result_rejects_invalid_decision() -> None:
    with pytest.raises(ValidationError):
        HRResult(
            session_id="hrsess-1",
            behavioral_score=80.0,
            culture_fit_score=80.0,
            decision="hire",  # type: ignore[arg-type]
            decision_reason="x",
        )


def test_hr_result_score_out_of_range_rejected() -> None:
    with pytest.raises(ValidationError):
        HRResult(
            session_id="hrsess-1",
            behavioral_score=120.0,  # above le=100
            culture_fit_score=50.0,
            decision="offer",
            decision_reason="x",
        )


def test_hr_session_round_trips_json() -> None:
    session = HRSession(
        id="hrsess-1",
        job_id="job-1",
        candidate_id="cand-1",
        question_set_id="hrqs-1",
        started_at=datetime.now(tz=timezone.utc),
        ended_at=datetime.now(tz=timezone.utc),
        behavioral_responses=[
            BehavioralResponse(
                question_id="q1",
                transcript="story...",
                response_seconds=30.0,
            )
        ],
        salary_negotiations=[_make_negotiation()],
        full_transcript="Ananya: hello\nCandidate: hi",
        heygen_session_id="stub-ananya-abcdef",
    )
    parsed = HRSession.model_validate_json(session.model_dump_json())
    assert parsed.id == "hrsess-1"
    assert len(parsed.behavioral_responses) == 1
    assert len(parsed.salary_negotiations) == 1


# ---------------------------------------------------------------------------
# Agent config sanity
# ---------------------------------------------------------------------------


def test_behavioral_generator_agent_is_configured() -> None:
    assert behavioral_generator_agent.name == "behavioral_generator_agent"
    assert behavioral_generator_agent.output_schema is BehavioralQuestionSet
    assert behavioral_generator_agent.disallow_transfer_to_parent is True
    assert behavioral_generator_agent.disallow_transfer_to_peers is True


def test_negotiator_agent_is_configured() -> None:
    assert negotiator_agent.name == "negotiator_agent"
    assert negotiator_agent.output_schema is SalaryNegotiation
    assert negotiator_agent.disallow_transfer_to_parent is True
    instruction = negotiator_agent.instruction or ""
    # Spot-check the policy is encoded in the system prompt.
    assert "MIN" in instruction
    assert "MAX" in instruction
    assert "1.30" in instruction


def test_scorer_agent_is_configured() -> None:
    assert scorer_agent.name == "hr_scorer_agent"
    assert scorer_agent.output_schema is HRResult


def test_run_hr_round_is_a_coroutine_function() -> None:
    assert asyncio.iscoroutinefunction(run_hr_round)


# ---------------------------------------------------------------------------
# HeyGen stub mode
# ---------------------------------------------------------------------------


def test_heygen_is_stub_mode_when_no_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HEYGEN_API_KEY", raising=False)
    assert is_stub_mode() is True


def test_heygen_is_stub_mode_false_when_key_present(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HEYGEN_API_KEY", "fake-key")
    assert is_stub_mode() is False


# ---------------------------------------------------------------------------
# Negotiation policy tests (the important ones)
# ---------------------------------------------------------------------------


def _patch_negotiator_with(
    responses: list[SalaryNegotiation],
) -> Any:
    """Patch the negotiator's ADK Runner to yield ``responses`` in order.

    Returns a context-manager-style ``with`` block. Each call to the
    runner yields the next pre-baked :class:`SalaryNegotiation` JSON.
    """

    call_idx = {"i": 0}

    async def fake_run_async(**_kwargs):  # noqa: ANN003 - test stub
        idx = call_idx["i"]
        call_idx["i"] = idx + 1
        if idx >= len(responses):
            return
        event = MagicMock()
        event.is_final_response.return_value = True
        part = MagicMock()
        part.text = responses[idx].model_dump_json()
        part.thought = False
        event.content = MagicMock(parts=[part])
        yield event

    runner_patch = patch("agents.hr_negotiator.negotiation.Runner")
    session_patch = patch("agents.hr_negotiator.negotiation.InMemorySessionService")
    return runner_patch, session_patch, fake_run_async


def _run_negotiation(
    *,
    band: tuple[float, float],
    ask: float,
    fake_responses: list[SalaryNegotiation],
    max_rounds: int = 3,
) -> list[SalaryNegotiation]:
    runner_patch, session_patch, fake_run_async = _patch_negotiator_with(fake_responses)
    with runner_patch as mock_runner_cls, session_patch as mock_session_cls:
        mock_session = MagicMock(id="sess-1")
        mock_session_service = MagicMock()
        mock_session_service.create_session = AsyncMock(return_value=mock_session)
        mock_session_cls.return_value = mock_session_service

        mock_runner = MagicMock()
        mock_runner.run_async = fake_run_async
        mock_runner_cls.return_value = mock_runner

        return asyncio.run(
            negotiate_salary(
                jd_range_lpa=band,
                candidate_ask_lpa=ask,
                max_rounds=max_rounds,
            )
        )


def test_negotiation_branch_1_ask_below_min_offers_min() -> None:
    """Candidate asks <= MIN -> Ananya offers MIN, agreed in 1 round."""
    band = (28.0, 45.0)
    fake = [
        _make_negotiation(
            round_no=1,
            ask=22.0,
            offer=28.0,
            agreed=True,
            reason="we can do 28 LPA, happy to extend that",
        )
    ]
    rounds = _run_negotiation(band=band, ask=22.0, fake_responses=fake)
    assert len(rounds) == 1
    assert rounds[0].agreed is True
    assert rounds[0].ananya_offer_lpa == 28.0  # MIN


def test_negotiation_branch_2_ask_within_band_meets_in_middle() -> None:
    """Candidate asks inside band -> Ananya leaves headroom on r1, closes on r2."""
    band = (28.0, 45.0)
    fake = [
        _make_negotiation(
            round_no=1, ask=35.0, offer=39.0, agreed=False, reason="we can stretch to 39"
        ),
        _make_negotiation(
            round_no=2, ask=37.0, offer=40.0, agreed=True, reason="let's close at 40"
        ),
    ]
    rounds = _run_negotiation(band=band, ask=35.0, fake_responses=fake)
    assert len(rounds) == 2
    assert rounds[1].agreed is True
    # Both offers must lie inside the band.
    for r in rounds:
        assert band[0] <= r.ananya_offer_lpa <= band[1]


def test_negotiation_branch_3_ask_above_max_offers_max_with_flexibility() -> None:
    """Candidate asks above MAX (but <= MAX*1.30) -> Ananya offers MAX + non-cash."""
    band = (28.0, 45.0)  # 1.30 * 45 = 58.5
    fake = [
        _make_negotiation(
            round_no=1,
            ask=55.0,
            offer=45.0,
            agreed=False,
            reason="band tops at 45 but we can add a joining bonus",
        ),
        _make_negotiation(
            round_no=2,
            ask=50.0,
            offer=45.0,
            agreed=True,
            reason="closing at 45 plus the joining bonus",
        ),
    ]
    rounds = _run_negotiation(band=band, ask=55.0, fake_responses=fake)
    assert len(rounds) == 2
    # The last offer must equal MAX (Ananya never goes above the band).
    assert rounds[-1].ananya_offer_lpa == 45.0
    assert rounds[-1].agreed is True


def test_negotiation_branch_4_ask_far_above_max_closes_politely() -> None:
    """Candidate asks > MAX*1.30 -> Ananya politely declines in 1 round."""
    band = (28.0, 45.0)  # 1.30 * 45 = 58.5
    fake = [
        _make_negotiation(
            round_no=1,
            ask=80.0,
            offer=45.0,
            agreed=False,
            reason="that's outside our band; happy to keep your details on file",
        )
    ]
    rounds = _run_negotiation(band=band, ask=80.0, fake_responses=fake)
    assert len(rounds) == 1
    assert rounds[0].agreed is False
    # The offer stays inside the band even when declining.
    assert rounds[0].ananya_offer_lpa == 45.0


def test_negotiation_clamps_offer_above_max_back_to_band() -> None:
    """If the LLM drifts above MAX, the helper snaps the offer back."""
    band = (28.0, 45.0)
    fake = [
        _make_negotiation(
            round_no=1,
            ask=40.0,
            offer=99.0,  # blatantly outside band -> must be clamped to 45.
            agreed=True,
            reason="enthusiastic but out-of-band",
        )
    ]
    rounds = _run_negotiation(band=band, ask=40.0, fake_responses=fake)
    assert len(rounds) == 1
    assert rounds[0].ananya_offer_lpa == 45.0


def test_negotiation_caps_at_max_rounds() -> None:
    """The loop never exceeds ``max_rounds`` even when no agreement."""
    band = (28.0, 45.0)
    fake = [
        _make_negotiation(round_no=1, ask=40.0, offer=42.0, agreed=False, reason="r1"),
        _make_negotiation(round_no=2, ask=41.0, offer=43.0, agreed=False, reason="r2"),
        _make_negotiation(round_no=3, ask=42.0, offer=44.0, agreed=False, reason="r3"),
    ]
    rounds = _run_negotiation(band=band, ask=40.0, fake_responses=fake, max_rounds=3)
    assert len(rounds) == 3
    for i, r in enumerate(rounds, start=1):
        assert r.round_no == i


def test_negotiation_rejects_invalid_band() -> None:
    with pytest.raises(ValueError):
        asyncio.run(
            negotiate_salary(
                jd_range_lpa=(50.0, 30.0),  # min > max
                candidate_ask_lpa=40.0,
            )
        )


def test_negotiation_rejects_zero_max_rounds() -> None:
    with pytest.raises(ValueError):
        asyncio.run(
            negotiate_salary(
                jd_range_lpa=(28.0, 45.0),
                candidate_ask_lpa=40.0,
                max_rounds=0,
            )
        )


# ---------------------------------------------------------------------------
# Mocked end-to-end run_hr_round
# ---------------------------------------------------------------------------


def test_run_hr_round_orchestrates_all_four_agents(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """End-to-end mock: stub HeyGen, stub each LLM, assert HRResult shape."""
    monkeypatch.delenv("HEYGEN_API_KEY", raising=False)

    fake_question_set = _make_question_set()
    fake_negotiation = [_make_negotiation(round_no=1, ask=30.0, offer=35.0, agreed=True)]
    fake_result = HRResult(
        session_id="will-be-overwritten",
        behavioral_score=82.0,
        culture_fit_score=78.0,
        final_salary_lpa=None,  # will be patched in by orchestrator
        salary_agreed=False,
        decision="offer",
        decision_reason="Strong storytelling, calm in negotiation, closed in r1.",
        role_concerns=[],
    )

    async def fake_generate(*args, **kwargs) -> BehavioralQuestionSet:  # noqa: ANN002, ANN003
        return fake_question_set

    async def fake_negotiate(*args, **kwargs) -> list[SalaryNegotiation]:  # noqa: ANN002, ANN003
        return fake_negotiation

    async def fake_score(*args, **kwargs) -> HRResult:  # noqa: ANN002, ANN003
        return fake_result.model_copy()

    with patch(
        "agents.hr_negotiator.agent._generate_behavioral_questions",
        side_effect=fake_generate,
    ), patch(
        "agents.hr_negotiator.agent.negotiate_salary",
        side_effect=fake_negotiate,
    ), patch(
        "agents.hr_negotiator.agent._score_hr_session",
        side_effect=fake_score,
    ):
        result = asyncio.run(
            run_hr_round(
                refined_jd=SAMPLE_REFINED_JD,
                candidate_id="cand-1",
                candidate_expected_salary_lpa=30.0,
                prior_results={"tech1": {"score": 80}},
            )
        )

    assert isinstance(result, HRResult)
    assert result.decision == "offer"
    # Salary fields are stamped from the last negotiation round by the
    # orchestrator, not from the scorer.
    assert result.salary_agreed is True
    assert result.final_salary_lpa == 35.0


def test_run_hr_round_handles_no_agreement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When negotiation never closes, final_salary_lpa is None."""
    monkeypatch.delenv("HEYGEN_API_KEY", raising=False)

    fake_question_set = _make_question_set()
    fake_negotiation = [
        _make_negotiation(round_no=1, ask=80.0, offer=45.0, agreed=False, reason="no")
    ]
    fake_result = HRResult(
        session_id="will-be-overwritten",
        behavioral_score=70.0,
        culture_fit_score=72.0,
        decision="maybe",
        decision_reason="Behavioural fine but salary expectation outside band.",
    )

    async def fake_generate(*args, **kwargs) -> BehavioralQuestionSet:  # noqa: ANN002, ANN003
        return fake_question_set

    async def fake_negotiate(*args, **kwargs) -> list[SalaryNegotiation]:  # noqa: ANN002, ANN003
        return fake_negotiation

    async def fake_score(*args, **kwargs) -> HRResult:  # noqa: ANN002, ANN003
        return fake_result.model_copy()

    with patch(
        "agents.hr_negotiator.agent._generate_behavioral_questions",
        side_effect=fake_generate,
    ), patch(
        "agents.hr_negotiator.agent.negotiate_salary",
        side_effect=fake_negotiate,
    ), patch(
        "agents.hr_negotiator.agent._score_hr_session",
        side_effect=fake_score,
    ):
        result = asyncio.run(
            run_hr_round(
                refined_jd=SAMPLE_REFINED_JD,
                candidate_id="cand-1",
                candidate_expected_salary_lpa=80.0,
            )
        )

    assert result.salary_agreed is False
    assert result.final_salary_lpa is None
    assert result.decision == "maybe"


# ---------------------------------------------------------------------------
# Skipped real-HeyGen integration test
# ---------------------------------------------------------------------------


@pytest.mark.skip(reason="needs HEYGEN_API_KEY and Vertex AI credentials")
def test_run_hr_round_against_live_heygen() -> None:
    """End-to-end smoke against live HeyGen + Vertex AI Gemini.

    Run manually with::

        GOOGLE_GENAI_USE_VERTEXAI=true \\
        GOOGLE_CLOUD_PROJECT=gemini-enterprise-475109 \\
        GOOGLE_CLOUD_LOCATION=us-central1 \\
        HEYGEN_API_KEY=... \\
        pytest tests/test_hr_negotiator.py::test_run_hr_round_against_live_heygen \\
            -k "not skip"
    """
    result = asyncio.run(
        run_hr_round(
            refined_jd=SAMPLE_REFINED_JD,
            candidate_id="cand-real",
            candidate_expected_salary_lpa=38.0,
        )
    )
    assert isinstance(result, HRResult)
    assert result.decision in {"offer", "maybe", "reject"}
