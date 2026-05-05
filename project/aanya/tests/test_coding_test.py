"""Unit and (skipped) integration tests for the Coding Test Engine."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import ValidationError

from agents.coding_test import (
    JUDGE0_LANGUAGE_IDS,
    CodingProblem,
    CodingResult,
    CodingSubmission,
    CodingTest,
    CodingTestResult,
    TestCase,
    TestCaseResult,
    aggregate_test_result,
    coding_test_agent,
    generate_coding_test,
    grade_submission,
    is_stub_mode,
    run_code,
)
from agents.coding_test.grader import _roll_up_status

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


def _make_problem(
    pid: str = "p1",
    *,
    test_cases: list[TestCase] | None = None,
    difficulty: str = "easy",
) -> CodingProblem:
    if test_cases is None:
        test_cases = [
            TestCase(input="1\n", expected_output="1", weight=1),
            TestCase(input="2\n", expected_output="2", weight=1),
            TestCase(input="0\n", expected_output="0", is_hidden=True, weight=2),
        ]
    return CodingProblem(
        id=pid,
        title="Echo the integer",
        description="Read an integer from stdin and print it back.",
        examples=[{"input": "1", "output": "1", "explanation": "Echo."}],
        constraints=["0 <= n <= 10^9", "Time limit: 2s"],
        function_signatures={
            "python": "def echo(n):",
            "javascript": "function echo(n) {}",
            "java": "static int echo(int n)",
            "cpp": "int echo(int n);",
        },
        starter_code={
            "python": "import sys\nprint(int(sys.stdin.read().strip()))",
            "javascript": "// TODO",
            "java": "// TODO",
            "cpp": "// TODO",
        },
        test_cases=test_cases,
        difficulty=difficulty,  # type: ignore[arg-type]
        skill_tested="Python",
    )


def _make_submission(problem_id: str = "p1") -> CodingSubmission:
    return CodingSubmission(
        problem_id=problem_id,
        candidate_id="cand-1",
        language="python",
        code="import sys\nprint(int(sys.stdin.read().strip()))",
        submitted_at=datetime.now(tz=timezone.utc),
    )


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------


def test_test_case_defaults_are_sensible() -> None:
    tc = TestCase(input="x", expected_output="y")
    assert tc.is_hidden is False
    assert tc.weight == 1


def test_coding_problem_round_trips_json() -> None:
    problem = _make_problem()
    payload = problem.model_dump_json()
    parsed = CodingProblem.model_validate_json(payload)
    assert parsed == problem


def test_coding_test_round_trips_json() -> None:
    test = CodingTest(
        id="ctest-1",
        job_id="job-1",
        problems=[_make_problem("p1"), _make_problem("p2", difficulty="medium")],
        total_time_minutes=60,
        generated_at=datetime.now(tz=timezone.utc),
        generation_seed={"seniority": "senior", "num_problems": 2},
    )
    parsed = CodingTest.model_validate_json(test.model_dump_json())
    assert parsed.id == "ctest-1"
    assert len(parsed.problems) == 2


@pytest.mark.parametrize("bad_score", [-1.0, 100.5, 200.0])
def test_coding_result_rejects_out_of_range_score(bad_score: float) -> None:
    with pytest.raises(ValidationError):
        CodingResult(
            submission_id="csub-1",
            problem_id="p1",
            candidate_id="cand-1",
            score=bad_score,
            passed_count=0,
            failed_count=0,
            total_count=0,
            per_test_breakdown=[],
            overall_status="wrong_answer",
            avg_runtime_ms=0.0,
            max_memory_kb=0.0,
        )


def test_coding_test_result_rejects_invalid_decision() -> None:
    result_kwargs = dict(
        submission_id="csub-1",
        problem_id="p1",
        candidate_id="cand-1",
        score=80.0,
        passed_count=8,
        failed_count=0,
        total_count=8,
        per_test_breakdown=[],
        overall_status="accepted",
        avg_runtime_ms=10.0,
        max_memory_kb=1024.0,
    )
    one = CodingResult(**result_kwargs)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        CodingTestResult(
            test_id="ctest-1",
            candidate_id="cand-1",
            per_problem_results=[one],
            aggregate_score=80.0,
            passed=True,
            decision="hire",  # type: ignore[arg-type]
            decision_reason="x",
        )


# ---------------------------------------------------------------------------
# Judge0 language map + stub mode
# ---------------------------------------------------------------------------


def test_judge0_language_ids_match_spec() -> None:
    """Language ids must match the Judge0 CE catalogue exactly."""
    assert JUDGE0_LANGUAGE_IDS == {
        "python": 71,
        "javascript": 63,
        "java": 62,
        "cpp": 54,
    }


def test_is_stub_mode_when_no_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JUDGE0_RAPIDAPI_KEY", raising=False)
    assert is_stub_mode() is True


def test_is_stub_mode_false_when_key_present(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JUDGE0_RAPIDAPI_KEY", "fake-key")
    assert is_stub_mode() is False


def test_run_code_stub_is_deterministic_with_seed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JUDGE0_RAPIDAPI_KEY", raising=False)
    monkeypatch.setenv("JUDGE0_STUB_SEED", "42")
    result_a = asyncio.run(
        run_code("python", "print(1)", "1\n", "1", test_case_index=0)
    )
    result_b = asyncio.run(
        run_code("python", "print(1)", "1\n", "1", test_case_index=0)
    )
    assert result_a.passed == result_b.passed
    assert result_a.expected_output == "1"


def test_run_code_stub_returns_test_case_result(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JUDGE0_RAPIDAPI_KEY", raising=False)
    monkeypatch.setenv("JUDGE0_STUB_SEED", "0")
    result = asyncio.run(
        run_code("python", "print(1)", "1\n", "1", test_case_index=3)
    )
    assert isinstance(result, TestCaseResult)
    assert result.test_case_index == 3
    assert result.status in {"accepted", "wrong_answer"}


# ---------------------------------------------------------------------------
# Status roll-up
# ---------------------------------------------------------------------------


def _tcr(idx: int, status: str, passed: bool) -> TestCaseResult:
    return TestCaseResult(
        test_case_index=idx,
        passed=passed,
        actual_output="x" if passed else None,
        expected_output="x",
        runtime_ms=10.0,
        memory_kb=1024.0,
        status=status,  # type: ignore[arg-type]
        error_message=None if passed else "boom",
    )


def test_roll_up_all_accepted() -> None:
    results = [_tcr(0, "accepted", True), _tcr(1, "accepted", True)]
    assert _roll_up_status(results) == "accepted"


def test_roll_up_compile_error_dominates() -> None:
    results = [_tcr(0, "compile_error", False), _tcr(1, "wrong_answer", False)]
    assert _roll_up_status(results) == "compile_error"


def test_roll_up_partial_when_mixed() -> None:
    results = [_tcr(0, "accepted", True), _tcr(1, "wrong_answer", False)]
    assert _roll_up_status(results) == "partial"


def test_roll_up_wrong_answer_when_no_passes() -> None:
    results = [_tcr(0, "wrong_answer", False), _tcr(1, "wrong_answer", False)]
    assert _roll_up_status(results) == "wrong_answer"


# ---------------------------------------------------------------------------
# grade_submission with mocked Judge0
# ---------------------------------------------------------------------------


def test_grade_submission_rejects_problem_id_mismatch() -> None:
    problem = _make_problem("p1")
    submission = _make_submission("p2")
    with pytest.raises(ValueError):
        asyncio.run(grade_submission(problem, submission))


def test_grade_submission_aggregates_weighted_score() -> None:
    """Two of three test cases pass; weights are 1+1+2 with the heavy one passing."""
    problem = _make_problem(
        test_cases=[
            TestCase(input="1\n", expected_output="1", weight=1),
            TestCase(input="2\n", expected_output="2", weight=1),
            TestCase(input="3\n", expected_output="3", weight=2, is_hidden=True),
        ]
    )
    submission = _make_submission()

    fake_results = [
        _tcr(0, "accepted", True),
        _tcr(1, "wrong_answer", False),
        _tcr(2, "accepted", True),
    ]

    async def fake_run_code(**kwargs: Any) -> TestCaseResult:
        return fake_results[kwargs["test_case_index"]]

    with patch("agents.coding_test.grader.run_code", side_effect=fake_run_code):
        result = asyncio.run(grade_submission(problem, submission))

    assert isinstance(result, CodingResult)
    # passed weight = 1 + 2 = 3; total weight = 4 -> 75%.
    assert result.score == 75.0
    assert result.passed_count == 2
    assert result.failed_count == 1
    assert result.total_count == 3
    assert result.overall_status == "partial"
    assert result.problem_id == "p1"
    assert result.candidate_id == "cand-1"


def test_grade_submission_handles_no_test_cases() -> None:
    problem = _make_problem(test_cases=[])
    submission = _make_submission()
    result = asyncio.run(grade_submission(problem, submission))
    assert result.score == 0.0
    assert result.total_count == 0
    assert result.overall_status == "wrong_answer"


# ---------------------------------------------------------------------------
# aggregate_test_result decision logic
# ---------------------------------------------------------------------------


def _result_with(score: float, problem_id: str = "p1") -> CodingResult:
    return CodingResult(
        submission_id=f"csub-{problem_id}",
        problem_id=problem_id,
        candidate_id="cand-1",
        score=score,
        passed_count=int(score / 10),
        failed_count=10 - int(score / 10),
        total_count=10,
        per_test_breakdown=[],
        overall_status="partial" if score < 100 else "accepted",
        avg_runtime_ms=10.0,
        max_memory_kb=1024.0,
    )


def _empty_test() -> CodingTest:
    return CodingTest(
        id="ctest-1",
        job_id="job-1",
        problems=[],
        total_time_minutes=60,
        generated_at=datetime.now(tz=timezone.utc),
        generation_seed={},
    )


def test_aggregate_shortlist_at_high_score() -> None:
    test = _empty_test()
    results = [_result_with(90, "p1"), _result_with(85, "p2")]
    rollup = aggregate_test_result(test, results)
    assert rollup.aggregate_score == 87.5
    assert rollup.passed is True
    assert rollup.decision == "shortlist"
    assert "p1=90/100" in rollup.decision_reason


def test_aggregate_maybe_at_borderline() -> None:
    test = _empty_test()
    results = [_result_with(70, "p1"), _result_with(60, "p2")]
    rollup = aggregate_test_result(test, results)
    assert rollup.aggregate_score == 65.0
    assert rollup.passed is True
    assert rollup.decision == "maybe"


def test_aggregate_reject_below_threshold() -> None:
    test = _empty_test()
    results = [_result_with(40, "p1"), _result_with(30, "p2")]
    rollup = aggregate_test_result(test, results)
    assert rollup.aggregate_score == 35.0
    assert rollup.passed is False
    assert rollup.decision == "reject"


def test_aggregate_rejects_empty_results() -> None:
    with pytest.raises(ValueError):
        aggregate_test_result(_empty_test(), [])


def test_aggregate_rejects_multiple_candidates() -> None:
    test = _empty_test()
    a = _result_with(80, "p1")
    b = _result_with(80, "p2")
    b = b.model_copy(update={"candidate_id": "cand-2"})
    with pytest.raises(ValueError):
        aggregate_test_result(test, [a, b])


# ---------------------------------------------------------------------------
# Agent config sanity
# ---------------------------------------------------------------------------


def test_coding_test_agent_is_configured() -> None:
    assert coding_test_agent.name == "coding_test_agent"
    assert coding_test_agent.model == "gemini-2.5-flash"
    assert coding_test_agent.output_schema is CodingTest
    assert coding_test_agent.disallow_transfer_to_parent is True
    assert coding_test_agent.disallow_transfer_to_peers is True
    instruction = coding_test_agent.instruction or ""
    assert "CodingTest" in instruction
    # Difficulty-by-seniority table must be present in the prompt so the
    # LLM has the calibration anchor.
    assert "senior" in instruction
    assert "easy" in instruction


def test_generate_coding_test_is_a_coroutine_function() -> None:
    assert asyncio.iscoroutinefunction(generate_coding_test)


# ---------------------------------------------------------------------------
# End-to-end mocked test (LLM stubbed out, Judge0 stub ON)
# ---------------------------------------------------------------------------


def test_generate_coding_test_drives_runner_without_live_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """End-to-end: mock the ADK Runner and assert provenance is patched."""
    monkeypatch.delenv("JUDGE0_RAPIDAPI_KEY", raising=False)

    fake_test = CodingTest(
        id="ctest-from-llm",
        job_id="will-be-overwritten",
        problems=[_make_problem("p1"), _make_problem("p2", difficulty="medium")],
        total_time_minutes=45,
        generated_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        generation_seed={},
    )

    final_event = MagicMock()
    final_event.is_final_response.return_value = True
    final_part = MagicMock()
    final_part.text = fake_test.model_dump_json()
    final_part.thought = False
    final_event.content = MagicMock(parts=[final_part])

    async def fake_run_async(**_kwargs):  # noqa: ANN003 - test stub
        yield final_event

    with patch("agents.coding_test.agent.Runner") as mock_runner_cls, patch(
        "agents.coding_test.agent.InMemorySessionService"
    ) as mock_session_cls:
        mock_session = MagicMock(id="sess-1")
        mock_session_service = MagicMock()
        mock_session_service.create_session = AsyncMock(return_value=mock_session)
        mock_session_cls.return_value = mock_session_service

        mock_runner = MagicMock()
        mock_runner.run_async = fake_run_async
        mock_runner_cls.return_value = mock_runner

        result = asyncio.run(
            generate_coding_test(
                refined_jd=SAMPLE_REFINED_JD,
                num_problems=2,
                time_limit_minutes=45,
                job_id="job-xyz",
            )
        )

    assert isinstance(result, CodingTest)
    assert result.job_id == "job-xyz"  # patched in by helper
    assert len(result.problems) == 2
    # generation_seed defaults are stamped from the JD + caller args.
    assert result.generation_seed["seniority"] == "senior"
    assert result.generation_seed["num_problems"] == 2
    assert "Python" in result.generation_seed["required_skills"]
    # Runner was called with our agent.
    mock_runner_cls.assert_called_once()
    _, kwargs = mock_runner_cls.call_args
    assert kwargs["agent"] is coding_test_agent


def test_grade_then_aggregate_pipeline(monkeypatch: pytest.MonkeyPatch) -> None:
    """grade_submission -> aggregate_test_result composes cleanly."""
    monkeypatch.delenv("JUDGE0_RAPIDAPI_KEY", raising=False)
    monkeypatch.setenv("JUDGE0_STUB_SEED", "7")  # deterministic stub.

    problem1 = _make_problem("p1")
    problem2 = _make_problem("p2", difficulty="medium")
    test = CodingTest(
        id="ctest-1",
        job_id="job-1",
        problems=[problem1, problem2],
        total_time_minutes=60,
        generated_at=datetime.now(tz=timezone.utc),
        generation_seed={"seniority": "senior"},
    )

    sub1 = _make_submission("p1")
    sub2 = _make_submission("p2")

    r1 = asyncio.run(grade_submission(problem1, sub1))
    r2 = asyncio.run(grade_submission(problem2, sub2))
    rollup = aggregate_test_result(test, [r1, r2])

    assert rollup.test_id == "ctest-1"
    assert rollup.candidate_id == "cand-1"
    assert 0.0 <= rollup.aggregate_score <= 100.0
    assert rollup.decision in {"shortlist", "maybe", "reject"}


# ---------------------------------------------------------------------------
# Skipped integration test (live Judge0 + Vertex AI)
# ---------------------------------------------------------------------------


@pytest.mark.skip(reason="needs Vertex AI credentials and JUDGE0_RAPIDAPI_KEY")
def test_generate_and_grade_against_live_apis() -> None:
    """End-to-end smoke against live Vertex AI Gemini + Judge0.

    Run manually with::

        GOOGLE_GENAI_USE_VERTEXAI=true \\
        GOOGLE_CLOUD_PROJECT=gemini-enterprise-475109 \\
        GOOGLE_CLOUD_LOCATION=us-central1 \\
        JUDGE0_RAPIDAPI_KEY=... \\
        pytest tests/test_coding_test.py::test_generate_and_grade_against_live_apis \\
            -k "not skip"
    """
    test = asyncio.run(
        generate_coding_test(SAMPLE_REFINED_JD, num_problems=2, job_id="job-real")
    )
    assert isinstance(test, CodingTest)
    assert len(test.problems) == 2

    submission = CodingSubmission(
        problem_id=test.problems[0].id,
        candidate_id="cand-real",
        language="python",
        code=test.problems[0].starter_code["python"],
        submitted_at=datetime.now(tz=timezone.utc),
    )
    graded = asyncio.run(grade_submission(test.problems[0], submission))
    assert isinstance(graded, CodingResult)
