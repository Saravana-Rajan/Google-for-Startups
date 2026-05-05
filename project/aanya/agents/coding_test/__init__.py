"""Coding Test Engine — generates and grades coding rounds via Judge0.

This package owns the ``type="coding"`` Round in HireJays' funnel. The LLM
side (:func:`generate_coding_test`) produces a tailored
:class:`CodingTest` from a refined JD; the grading side
(:func:`grade_submission` and :func:`aggregate_test_result`) executes
candidate code through Judge0 and rolls the per-test verdicts into a
final :class:`CodingTestResult` with a calibrated decision bucket.

Public surface re-exported here so callers only need to import from
``agents.coding_test``.
"""

from .agent import (
    coding_test_agent,
    generate_coding_test,
    new_invocation_id,
)
from .grader import aggregate_test_result, grade_submission
from .judge0 import JUDGE0_LANGUAGE_IDS, is_stub_mode, run_code
from .schemas import (
    CodingDecision,
    CodingLanguage,
    CodingOverallStatus,
    CodingProblem,
    CodingResult,
    CodingSubmission,
    CodingTest,
    CodingTestResult,
    CodingTestStatus,
    TestCase,
    TestCaseResult,
)

__all__: list[str] = [
    # Agent + helpers
    "coding_test_agent",
    "generate_coding_test",
    "new_invocation_id",
    # Grader
    "grade_submission",
    "aggregate_test_result",
    # Judge0
    "run_code",
    "is_stub_mode",
    "JUDGE0_LANGUAGE_IDS",
    # Schemas
    "TestCase",
    "TestCaseResult",
    "CodingProblem",
    "CodingTest",
    "CodingSubmission",
    "CodingResult",
    "CodingTestResult",
    # Literal types
    "CodingLanguage",
    "CodingTestStatus",
    "CodingOverallStatus",
    "CodingDecision",
]
