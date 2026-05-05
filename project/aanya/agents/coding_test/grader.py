"""Grading layer for the Coding Test Engine.

Two responsibilities:

  * :func:`grade_submission` runs every test case for one problem
    submission through Judge0 (or its stub) and aggregates the per-test
    results into a single :class:`CodingResult`.
  * :func:`aggregate_test_result` rolls up per-problem
    :class:`CodingResult` objects into a final :class:`CodingTestResult`
    with a recommendation bucket calibrated to mirror the Resume Scorer
    (>= 80 shortlist, >= 60 maybe, else reject).

Both are pure(-ish) functions: they take the schemas as input and
return new schemas; persistence is the caller's responsibility (the
coordinator writes the result into ``rounds/{id}.raw_responses`` with
``type="coding"``).
"""

from __future__ import annotations

import asyncio
import uuid
from collections import Counter

from .judge0 import run_code
from .schemas import (
    CodingDecision,
    CodingOverallStatus,
    CodingProblem,
    CodingResult,
    CodingSubmission,
    CodingTest,
    CodingTestResult,
    CodingTestStatus,
    TestCaseResult,
)

# ---------------------------------------------------------------------------
# Per-problem grading
# ---------------------------------------------------------------------------


async def grade_submission(
    problem: CodingProblem,
    submission: CodingSubmission,
) -> CodingResult:
    """Grade one candidate submission against every test case in ``problem``.

    Each test case is executed concurrently via :func:`judge0.run_code`,
    then the per-test results are aggregated into a weighted score and a
    roll-up overall status.

    Args:
        problem: Problem definition (incl. ``test_cases`` and limits).
        submission: Candidate's source code + language.

    Returns:
        A populated :class:`CodingResult`.

    Raises:
        ValueError: If ``submission.problem_id`` does not match
            ``problem.id`` (caller bug — submissions must be routed to
            their owning problem).
    """

    if submission.problem_id != problem.id:
        raise ValueError(
            "submission.problem_id does not match problem.id: "
            f"{submission.problem_id!r} vs {problem.id!r}"
        )

    submission_id = f"csub-{uuid.uuid4()}"

    if not problem.test_cases:
        return CodingResult(
            submission_id=submission_id,
            problem_id=problem.id,
            candidate_id=submission.candidate_id,
            score=0.0,
            passed_count=0,
            failed_count=0,
            total_count=0,
            per_test_breakdown=[],
            overall_status="wrong_answer",
            avg_runtime_ms=0.0,
            max_memory_kb=0.0,
        )

    # Fire all test cases in parallel — Judge0 handles each as a separate
    # submission anyway, so we may as well overlap the I/O.
    tasks = [
        run_code(
            language=submission.language,
            code=submission.code,
            stdin=tc.input,
            expected_stdout=tc.expected_output,
            time_limit=problem.time_limit_seconds,
            memory_limit_mb=problem.memory_limit_mb,
            test_case_index=index,
        )
        for index, tc in enumerate(problem.test_cases)
    ]
    per_test: list[TestCaseResult] = await asyncio.gather(*tasks)

    # Weighted score: sum of weights of passed tests / total weight * 100.
    total_weight = sum(tc.weight for tc in problem.test_cases)
    passed_weight = sum(
        tc.weight
        for tc, result in zip(problem.test_cases, per_test, strict=True)
        if result.passed
    )
    score = round((passed_weight / total_weight) * 100, 2) if total_weight else 0.0

    passed_count = sum(1 for r in per_test if r.passed)
    failed_count = len(per_test) - passed_count

    overall_status = _roll_up_status(per_test)

    runtimes = [r.runtime_ms for r in per_test if r.runtime_ms is not None]
    memories = [r.memory_kb for r in per_test if r.memory_kb is not None]
    avg_runtime_ms = round(sum(runtimes) / len(runtimes), 2) if runtimes else 0.0
    max_memory_kb = round(max(memories), 2) if memories else 0.0

    return CodingResult(
        submission_id=submission_id,
        problem_id=problem.id,
        candidate_id=submission.candidate_id,
        score=score,
        passed_count=passed_count,
        failed_count=failed_count,
        total_count=len(per_test),
        per_test_breakdown=per_test,
        overall_status=overall_status,
        avg_runtime_ms=avg_runtime_ms,
        max_memory_kb=max_memory_kb,
    )


def _roll_up_status(per_test: list[TestCaseResult]) -> CodingOverallStatus:
    """Compute the problem-level status from the per-test verdicts.

    Rules:
      * All accepted -> ``accepted``.
      * Any compile_error -> ``compile_error`` (it's terminal).
      * Mixed pass/fail -> ``partial``.
      * Otherwise the most common failure mode wins; ties resolved by
        the canonical severity order (compile > runtime > timeout >
        wrong_answer).

    Args:
        per_test: Per-test results in execution order.

    Returns:
        Roll-up :data:`CodingOverallStatus`.
    """

    if not per_test:
        return "wrong_answer"

    statuses: list[CodingTestStatus] = [r.status for r in per_test]
    if all(s == "accepted" for s in statuses):
        return "accepted"

    if "compile_error" in statuses:
        return "compile_error"

    if any(r.passed for r in per_test):
        return "partial"

    # No passes — pick the dominant failure mode, breaking ties by severity.
    severity_order: list[CodingOverallStatus] = [
        "runtime_error",
        "time_limit",
        "wrong_answer",
    ]
    counts = Counter(s for s in statuses if s != "accepted")
    if not counts:
        return "wrong_answer"
    top_count = max(counts.values())
    candidates = [s for s, c in counts.items() if c == top_count]
    for candidate in severity_order:
        if candidate in candidates:
            return candidate
    # Fall back: cast the first candidate; it must be a CodingOverallStatus
    # member because the per-test enum is a strict subset.
    first = candidates[0]
    if first in {"accepted", "partial", "wrong_answer", "runtime_error",
                 "time_limit", "compile_error"}:
        return first  # type: ignore[return-value]
    return "wrong_answer"


# ---------------------------------------------------------------------------
# Test-level aggregation
# ---------------------------------------------------------------------------


def aggregate_test_result(
    test: CodingTest,
    per_problem_results: list[CodingResult],
    pass_threshold: float = 60.0,
) -> CodingTestResult:
    """Roll up per-problem results into a single :class:`CodingTestResult`.

    Args:
        test: The :class:`CodingTest` the submissions belong to. Used to
            propagate ``test.id`` and to validate problem coverage.
        per_problem_results: One :class:`CodingResult` per problem in
            ``test``. Ordering does not matter; the function looks them
            up by ``problem_id``.
        pass_threshold: Aggregate score (0-100) required to set
            ``passed=True``. Default mirrors the Resume Scorer's "maybe"
            floor (60).

    Returns:
        A populated :class:`CodingTestResult` with a calibrated decision
        bucket and a short human-readable reason.

    Raises:
        ValueError: If ``per_problem_results`` is empty, or if the
            results refer to more than one candidate.
    """

    if not per_problem_results:
        raise ValueError("per_problem_results must not be empty.")

    candidate_ids = {r.candidate_id for r in per_problem_results}
    if len(candidate_ids) != 1:
        raise ValueError(
            "all per_problem_results must belong to a single candidate; "
            f"found {sorted(candidate_ids)}"
        )
    candidate_id = candidate_ids.pop()

    aggregate_score = round(
        sum(r.score for r in per_problem_results) / len(per_problem_results),
        2,
    )
    passed = aggregate_score >= pass_threshold

    decision: CodingDecision
    if aggregate_score >= 80.0:
        decision = "shortlist"
    elif aggregate_score >= pass_threshold:
        decision = "maybe"
    else:
        decision = "reject"

    decision_reason = _build_decision_reason(
        aggregate_score=aggregate_score,
        per_problem_results=per_problem_results,
        decision=decision,
        pass_threshold=pass_threshold,
    )

    return CodingTestResult(
        test_id=test.id,
        candidate_id=candidate_id,
        per_problem_results=per_problem_results,
        aggregate_score=aggregate_score,
        passed=passed,
        decision=decision,
        decision_reason=decision_reason,
    )


def _build_decision_reason(
    aggregate_score: float,
    per_problem_results: list[CodingResult],
    decision: CodingDecision,
    pass_threshold: float,
) -> str:
    """Render a short justification string for the decision bucket.

    Args:
        aggregate_score: Mean per-problem score (0-100).
        per_problem_results: Per-problem results, used to surface
            problem-level breakdowns in the message.
        decision: Decision bucket assigned to the candidate.
        pass_threshold: The threshold used (echoed for transparency).

    Returns:
        Human-readable one-line reason.
    """

    breakdown = ", ".join(
        f"{r.problem_id}={r.score:.0f}/100 ({r.passed_count}/{r.total_count} cases)"
        for r in per_problem_results
    )
    if decision == "shortlist":
        verdict = "Strong coding performance"
    elif decision == "maybe":
        verdict = (
            f"Borderline at {aggregate_score:.0f}/100 "
            f"(threshold {pass_threshold:.0f})"
        )
    else:
        verdict = (
            f"Below threshold at {aggregate_score:.0f}/100 "
            f"(threshold {pass_threshold:.0f})"
        )
    return f"{verdict}: {breakdown}."


__all__: list[str] = [
    "grade_submission",
    "aggregate_test_result",
]
