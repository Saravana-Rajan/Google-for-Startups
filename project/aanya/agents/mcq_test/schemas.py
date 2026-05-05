"""Pydantic v2 schemas for the MCQ Test Engine.

Defines the wire-level contract for the four documents that flow through
the MCQ pipeline:

    * :class:`MCQQuestion` -- a single multiple-choice question.
    * :class:`MCQTest`     -- a generated test (set of questions for a job).
    * :class:`MCQResponse` -- a candidate's submission.
    * :class:`MCQResult`   -- the deterministic grading outcome.

These models are the contract the LLM is forced into via ``output_schema``
and the contract the deterministic grader (``grader.grade_mcq``) consumes.
Downstream agents (Coordinator, Auto Notifier, Scheduler) read
:class:`MCQResult` to gate the candidate funnel; the round-level fields
(``score``, ``passed``, ``decision``) map 1:1 onto
``backend.db.schema.Round`` so persistence is a thin transformation.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# ---------------------------------------------------------------------------
# Literal enums
# ---------------------------------------------------------------------------

MCQDifficulty = Literal["easy", "medium", "hard"]
"""Difficulty bucket for a single :class:`MCQQuestion`."""

MCQCategory = Literal[
    "technical_python",
    "technical_general",
    "aptitude_logic",
    "aptitude_math",
    "aptitude_english",
]
"""Question category. The Generator mixes 70% technical_* + 30% aptitude_*."""

MCQDecision = Literal["shortlist", "maybe", "reject"]
"""Hiring decision derived from the test score by the grader."""


# ---------------------------------------------------------------------------
# MCQQuestion
# ---------------------------------------------------------------------------


class MCQQuestion(BaseModel):
    """A single multiple-choice question.

    Attributes:
        id: Stable per-test id, e.g. ``"q_001"`` -- used as the key in
            :attr:`MCQResponse.answers`.
        stem: The natural-language question text shown to the candidate.
        options: Exactly four answer choices in the order the candidate
            sees them. The candidate selects an index in ``[0, 3]``.
        correct_answer_index: Zero-based index into :attr:`options` of the
            single correct answer.
        difficulty: Difficulty bucket, used by the Generator to enforce
            the seniority-aware mix.
        category: Topical bucket (technical vs aptitude sub-types).
        skill_tested: Optional pointer back to the JD skill this question
            probes (e.g. ``"FastAPI"``). ``None`` for aptitude questions.
        explanation: Recruiter-facing rationale for the correct answer.
            Never shown to the candidate.
    """

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Stable per-test question id, e.g. 'q_001'.")
    stem: str = Field(description="Question text shown to the candidate.")
    options: list[str] = Field(
        description="Exactly four answer choices, candidate picks one.",
    )
    correct_answer_index: int = Field(
        ge=0,
        le=3,
        description="Index into ``options`` of the single correct answer.",
    )
    difficulty: MCQDifficulty
    category: MCQCategory
    skill_tested: str | None = Field(
        default=None,
        description="JD skill this question maps to; None for aptitude.",
    )
    explanation: str = Field(
        description="Why the correct answer is correct (recruiter-only).",
    )

    @field_validator("options", mode="after")
    @classmethod
    def _exactly_four_options(cls, value: list[str]) -> list[str]:
        """Enforce the four-options-per-question contract.

        Args:
            value: Candidate option list supplied by the LLM.

        Returns:
            The unchanged list when valid.

        Raises:
            ValueError: If the list does not contain exactly four entries
                or if any entry is empty / whitespace-only.
        """

        if len(value) != 4:
            raise ValueError(
                f"MCQQuestion.options must have exactly 4 entries, got {len(value)}.",
            )
        if any(not opt.strip() for opt in value):
            raise ValueError("MCQQuestion.options entries must be non-empty.")
        return value


# ---------------------------------------------------------------------------
# MCQTest
# ---------------------------------------------------------------------------


class MCQTest(BaseModel):
    """A generated MCQ test bound to a single Job.

    Attributes:
        id: Stable test id (caller-assigned UUID).
        job_id: FK to ``jobs/{id}`` -- the Job this test was generated for.
        questions: Ordered list of questions; order is the order the
            candidate sees.
        total_marks: Maximum possible marks (one mark per question).
        time_limit_minutes: Hard time cap shown to the candidate.
        generated_at: When the LLM produced this test (UTC).
        generation_seed: Echo of the JD inputs used to build the prompt --
            kept for reproducibility / audit.
    """

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="Stable test id (UUID).")
    job_id: str = Field(description="FK to ``jobs/{id}``.")
    questions: list[MCQQuestion]
    total_marks: int = Field(ge=1, description="Max possible marks; equals len(questions).")
    time_limit_minutes: int = Field(default=30, ge=1, le=240)
    generated_at: datetime
    generation_seed: dict[str, Any] = Field(
        default_factory=dict,
        description="JD fields the prompt was built from; kept for audit.",
    )

    @field_validator("questions", mode="after")
    @classmethod
    def _non_empty_unique_ids(cls, value: list[MCQQuestion]) -> list[MCQQuestion]:
        """Require at least one question and unique ids.

        Args:
            value: The proposed question list.

        Returns:
            The unchanged list when valid.

        Raises:
            ValueError: On empty input or duplicate ``id``s.
        """

        if not value:
            raise ValueError("MCQTest.questions must contain at least one question.")
        ids = [q.id for q in value]
        if len(set(ids)) != len(ids):
            raise ValueError("MCQTest.questions must have unique ids.")
        return value

    @field_validator("total_marks", mode="after")
    @classmethod
    def _marks_match_questions(cls, value: int, info: Any) -> int:
        """Ensure ``total_marks == len(questions)``.

        Args:
            value: The supplied total.
            info: Pydantic ``ValidationInfo`` with sibling fields.

        Returns:
            The validated value.

        Raises:
            ValueError: When the total disagrees with the question count.
        """

        questions = info.data.get("questions")
        if questions is not None and value != len(questions):
            raise ValueError(
                f"MCQTest.total_marks ({value}) must equal len(questions) "
                f"({len(questions)}).",
            )
        return value


# ---------------------------------------------------------------------------
# MCQResponse
# ---------------------------------------------------------------------------


class MCQResponse(BaseModel):
    """A candidate's submission against a specific :class:`MCQTest`.

    Attributes:
        test_id: FK to :attr:`MCQTest.id` this response answers.
        candidate_id: FK to ``candidates/{id}``.
        answers: Mapping of ``question_id -> chosen_option_index``. A
            missing key is treated as "unanswered" by the grader.
        started_at: When the candidate opened the test (UTC).
        submitted_at: When the candidate submitted (UTC). Must be
            ``>= started_at``.
        time_spent_seconds: Wall-clock seconds spent on the test, computed
            client-side and validated server-side against the timestamps.
    """

    model_config = ConfigDict(extra="forbid")

    test_id: str
    candidate_id: str
    answers: dict[str, int] = Field(
        default_factory=dict,
        description="question_id -> chosen option index in [0, 3].",
    )
    started_at: datetime
    submitted_at: datetime
    time_spent_seconds: int = Field(ge=0)

    @field_validator("answers", mode="after")
    @classmethod
    def _answer_indices_in_range(cls, value: dict[str, int]) -> dict[str, int]:
        """Reject answer indices outside ``[0, 3]``.

        Args:
            value: The answers dict.

        Returns:
            The unchanged dict when valid.

        Raises:
            ValueError: If any value is not an int in ``[0, 3]``.
        """

        for qid, idx in value.items():
            if not isinstance(idx, int) or idx < 0 or idx > 3:
                raise ValueError(
                    f"MCQResponse.answers[{qid!r}]={idx!r} must be an int in [0, 3].",
                )
        return value

    @field_validator("submitted_at", mode="after")
    @classmethod
    def _submitted_after_started(cls, value: datetime, info: Any) -> datetime:
        """Validate ``submitted_at >= started_at``.

        Args:
            value: Proposed submission timestamp.
            info: Pydantic ``ValidationInfo``.

        Returns:
            The validated value.

        Raises:
            ValueError: When the submission predates the start.
        """

        started = info.data.get("started_at")
        if started is not None and value < started:
            raise ValueError("MCQResponse.submitted_at must be >= started_at.")
        return value


# ---------------------------------------------------------------------------
# MCQResult
# ---------------------------------------------------------------------------


class MCQResult(BaseModel):
    """Deterministic grading outcome for one :class:`MCQResponse`.

    Produced by :func:`agents.mcq_test.grader.grade_mcq` -- this model is
    the canonical record persisted into ``backend.db.schema.Round`` for
    rounds with ``type="mcq"``.

    Attributes:
        response_id: Caller-assigned id of the underlying response.
        test_id: FK to :attr:`MCQTest.id`.
        candidate_id: FK to ``candidates/{id}``.
        score: Percentage in ``[0, 100]`` -- ``correct / total * 100``.
        correct_count: Number of correctly-answered questions.
        incorrect_count: Number of incorrectly-answered questions.
        unanswered_count: Number of questions with no submitted answer.
        per_question_breakdown: One dict per question with shape
            ``{"question_id": str, "candidate_answer": int | None,
            "correct_answer": int, "correct": bool}``.
        passed: Whether the candidate met or exceeded the pass threshold
            (default 60%).
        decision: Hiring decision derived purely from ``score``:
            ``>=80 shortlist``, ``60-79 maybe``, ``<60 reject``.
        decision_reason: Human-readable one-sentence explanation.
    """

    model_config = ConfigDict(extra="forbid")

    response_id: str
    test_id: str
    candidate_id: str
    score: float = Field(ge=0.0, le=100.0)
    correct_count: int = Field(ge=0)
    incorrect_count: int = Field(ge=0)
    unanswered_count: int = Field(ge=0)
    per_question_breakdown: list[dict[str, Any]] = Field(default_factory=list)
    passed: bool
    decision: MCQDecision
    decision_reason: str


__all__ = [
    "MCQDifficulty",
    "MCQCategory",
    "MCQDecision",
    "MCQQuestion",
    "MCQTest",
    "MCQResponse",
    "MCQResult",
]
