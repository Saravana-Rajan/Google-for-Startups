"""Pydantic v2 schemas for the Coding Test Engine.

Defines the wire format used by the Coding Test agent, the Judge0 grader,
and the Round persistence layer. ``CodingTest`` is what the LLM produces
(the problem set tailored to a refined JD); ``CodingSubmission`` is what
a candidate submits per problem; ``CodingResult`` and ``CodingTestResult``
are what the grader returns and what gets written into the
``rounds/{id}.raw_responses`` blob with ``type="coding"``.

All schemas are Pydantic v2 and intentionally pure-data (no I/O methods)
so they can be safely round-tripped through Firestore, the LLM
``output_schema`` mechanism, and the FastAPI surface.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Test cases & problem definition
# ---------------------------------------------------------------------------


class TestCase(BaseModel):
    """A single graded I/O example for a coding problem.

    Attributes:
        input: stdin (or stringified function args) fed to the candidate
            program.
        expected_output: Exact stdout the candidate program must produce.
        is_hidden: When ``True``, the test is graded but never shown to the
            candidate during the test session.
        weight: Per-test weighting for score aggregation. Hidden / edge
            cases typically carry a higher weight.
    """

    input: str
    expected_output: str
    is_hidden: bool = False
    weight: int = Field(default=1, ge=1, le=10)


class CodingProblem(BaseModel):
    """A single coding problem the candidate must solve.

    Attributes:
        id: Stable identifier for the problem within its parent
            ``CodingTest`` (e.g. ``"p1"``).
        title: Short human-readable title.
        description: Markdown-formatted problem statement.
        examples: 2-3 worked examples; each entry contains ``input``,
            ``output`` and ``explanation`` keys.
        constraints: Bullet list of constraints (e.g.
            ``"1 <= n <= 10^5"``, ``"Time limit: 2s"``).
        function_signatures: Per-language function signature line, keyed
            by language identifier.
        starter_code: Per-language starter snippet the candidate edits.
        test_cases: Graded I/O cases (typically 3 visible + 5 hidden).
        difficulty: One of ``easy``/``medium``/``hard``.
        skill_tested: Which JD ``required_skills`` entry this problem
            maps to (e.g. ``"Python"``, ``"Data Structures"``).
        time_limit_seconds: Wall-clock limit per test case.
        memory_limit_mb: Memory cap per test case.
    """

    id: str
    title: str
    description: str
    examples: list[dict] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    function_signatures: dict[str, str] = Field(default_factory=dict)
    starter_code: dict[str, str] = Field(default_factory=dict)
    test_cases: list[TestCase] = Field(default_factory=list)
    difficulty: Literal["easy", "medium", "hard"]
    skill_tested: str
    time_limit_seconds: int = Field(default=2, ge=1, le=30)
    memory_limit_mb: int = Field(default=256, ge=64, le=1024)


class CodingTest(BaseModel):
    """A bundle of coding problems generated for a specific Job.

    Attributes:
        id: Stable test identifier (typically a UUID string).
        job_id: Foreign key into ``jobs/{id}``.
        problems: Problem set (default 2 problems).
        total_time_minutes: Wall-clock budget the candidate has to finish
            all problems.
        generated_at: When the LLM produced this test.
        generation_seed: Inputs that drove generation (refined JD slice,
            seniority, num_problems). Persisted for reproducibility.
    """

    id: str
    job_id: str
    problems: list[CodingProblem]
    total_time_minutes: int = Field(default=60, ge=10, le=240)
    generated_at: datetime
    generation_seed: dict = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Submission & per-test result
# ---------------------------------------------------------------------------


CodingLanguage = Literal["python", "javascript", "java", "cpp"]
"""Languages the engine supports end-to-end (LLM starter + Judge0 grading)."""


CodingTestStatus = Literal[
    "accepted",
    "wrong_answer",
    "runtime_error",
    "time_limit",
    "compile_error",
    "memory_limit",
]
"""Per-test execution outcome reported by Judge0."""


class CodingSubmission(BaseModel):
    """A candidate's code submission for a single problem.

    Attributes:
        problem_id: ``CodingProblem.id`` this submission targets.
        candidate_id: ``Candidate.id`` of the submitter.
        language: Language identifier; constrained to the supported set.
        code: Raw source code the candidate submitted.
        submitted_at: Timestamp of submission (UTC recommended).
    """

    problem_id: str
    candidate_id: str
    language: CodingLanguage
    code: str
    submitted_at: datetime


class TestCaseResult(BaseModel):
    """Per-test-case result returned by the Judge0 grader.

    Attributes:
        test_case_index: Position of the test case inside the problem's
            ``test_cases`` list.
        passed: ``True`` iff ``status == "accepted"``.
        actual_output: Captured stdout from the candidate program (may be
            ``None`` on compile errors).
        expected_output: The graded expected output for this test case.
        runtime_ms: Wall-clock execution time in ms (``None`` on compile
            errors).
        memory_kb: Peak memory in KB (``None`` on compile errors).
        status: Judge0-style status verdict.
        error_message: Compiler / runtime error text when present.
    """

    test_case_index: int = Field(ge=0)
    passed: bool
    actual_output: str | None
    expected_output: str
    runtime_ms: float | None
    memory_kb: float | None
    status: CodingTestStatus
    error_message: str | None = None


# ---------------------------------------------------------------------------
# Aggregated results
# ---------------------------------------------------------------------------


CodingOverallStatus = Literal[
    "accepted",
    "partial",
    "wrong_answer",
    "runtime_error",
    "time_limit",
    "compile_error",
]
"""Roll-up status for one problem's worth of test cases."""


CodingDecision = Literal["shortlist", "maybe", "reject"]
"""Final decision bucket for the whole coding round."""


class CodingResult(BaseModel):
    """Aggregated grading result for a single problem submission.

    Attributes:
        submission_id: Identifier of the submission this result belongs to.
        problem_id: ``CodingProblem.id`` graded.
        candidate_id: ``Candidate.id`` of the submitter.
        score: Weighted percentage in ``[0, 100]`` (sum of passed
            weights / sum of all weights * 100).
        passed_count: Number of test cases that returned ``"accepted"``.
        failed_count: Number of non-accepted test cases.
        total_count: Total number of test cases graded.
        per_test_breakdown: Per-test-case results in original order.
        overall_status: ``accepted`` if all pass, ``partial`` for any
            mixed result, otherwise the dominant failure mode.
        avg_runtime_ms: Mean runtime across executed test cases.
        max_memory_kb: Max memory across executed test cases.
    """

    submission_id: str
    problem_id: str
    candidate_id: str
    score: float = Field(ge=0, le=100)
    passed_count: int = Field(ge=0)
    failed_count: int = Field(ge=0)
    total_count: int = Field(ge=0)
    per_test_breakdown: list[TestCaseResult]
    overall_status: CodingOverallStatus
    avg_runtime_ms: float = Field(ge=0)
    max_memory_kb: float = Field(ge=0)


class CodingTestResult(BaseModel):
    """Final result for an entire coding round (all problems).

    Attributes:
        test_id: ``CodingTest.id`` this result belongs to.
        candidate_id: ``Candidate.id`` of the submitter.
        per_problem_results: One ``CodingResult`` per problem in the test.
        aggregate_score: Mean of per-problem scores in ``[0, 100]``.
        passed: ``True`` iff ``aggregate_score >= pass_threshold``.
        decision: ``shortlist`` (>= 80), ``maybe`` (>= 60), else
            ``reject`` — calibrated to mirror the Resume Scorer thresholds.
        decision_reason: Human-readable justification for the decision.
    """

    test_id: str
    candidate_id: str
    per_problem_results: list[CodingResult]
    aggregate_score: float = Field(ge=0, le=100)
    passed: bool
    decision: CodingDecision
    decision_reason: str


__all__: list[str] = [
    # Languages / status enums
    "CodingLanguage",
    "CodingTestStatus",
    "CodingOverallStatus",
    "CodingDecision",
    # Schemas
    "TestCase",
    "CodingProblem",
    "CodingTest",
    "CodingSubmission",
    "TestCaseResult",
    "CodingResult",
    "CodingTestResult",
]
