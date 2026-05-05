"""Deterministic grader for MCQ submissions.

This module is the source of truth for MCQ scoring. The LLM only authors
the test; grading is a pure function so the score is auditable, fast, and
free of model variance.
"""

from __future__ import annotations

import uuid
from typing import Any

from .schemas import MCQDecision, MCQResponse, MCQResult, MCQTest

# Score thresholds for the qualitative decision bucket.
_SHORTLIST_THRESHOLD = 80.0
_MAYBE_THRESHOLD = 60.0


def _bucket(score: float) -> tuple[MCQDecision, str]:
    """Map a score to a decision label and a short verb fragment.

    Args:
        score: Percentage in ``[0, 100]``.

    Returns:
        ``(decision, verb_fragment)`` where ``verb_fragment`` is the past-
        tense phrase used to compose ``decision_reason``.
    """

    if score >= _SHORTLIST_THRESHOLD:
        return "shortlist", "shortlisted"
    if score >= _MAYBE_THRESHOLD:
        return "maybe", "borderline -- flagged for human review"
    return "reject", "rejected"


def grade_mcq(
    test: MCQTest,
    response: MCQResponse,
    pass_threshold: float = 60.0,
) -> MCQResult:
    """Grade a candidate's MCQ submission against the source test.

    Pure function -- no I/O, no model calls. Counts correct, incorrect,
    and unanswered questions, computes a percentage score, and applies
    fixed bucketing rules to produce a hiring decision.

    Args:
        test: The :class:`MCQTest` the candidate sat. ``test.id`` must
            match ``response.test_id``.
        response: The candidate's :class:`MCQResponse`. Answers map
            ``question_id -> chosen_option_index``; missing keys are
            counted as unanswered.
        pass_threshold: Percentage at or above which the candidate is
            marked ``passed=True``. Defaults to 60.0. The qualitative
            ``decision`` is independent of this threshold (it always
            uses 80 / 60 cutoffs).

    Returns:
        A fully-populated :class:`MCQResult`.

    Raises:
        ValueError: If ``response.test_id != test.id``.
    """

    if response.test_id != test.id:
        raise ValueError(
            f"MCQResponse.test_id ({response.test_id!r}) does not match "
            f"MCQTest.id ({test.id!r}).",
        )

    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0
    breakdown: list[dict[str, Any]] = []

    for question in test.questions:
        candidate_answer = response.answers.get(question.id)
        if candidate_answer is None:
            unanswered_count += 1
            is_correct = False
        else:
            is_correct = candidate_answer == question.correct_answer_index
            if is_correct:
                correct_count += 1
            else:
                incorrect_count += 1

        breakdown.append(
            {
                "question_id": question.id,
                "candidate_answer": candidate_answer,
                "correct_answer": question.correct_answer_index,
                "correct": is_correct,
            },
        )

    total = len(test.questions)
    # Guard against division-by-zero even though MCQTest validation
    # already requires len(questions) >= 1; cheap defence-in-depth.
    score = round((correct_count / total) * 100.0, 2) if total else 0.0
    passed = score >= pass_threshold
    decision, verb = _bucket(score)

    decision_reason = (
        f"Scored {score:.0f}% ({correct_count}/{total}) -- {verb}."
    )

    return MCQResult(
        response_id=getattr(response, "id", None) or f"resp-{uuid.uuid4()}",
        test_id=test.id,
        candidate_id=response.candidate_id,
        score=score,
        correct_count=correct_count,
        incorrect_count=incorrect_count,
        unanswered_count=unanswered_count,
        per_question_breakdown=breakdown,
        passed=passed,
        decision=decision,
        decision_reason=decision_reason,
    )


__all__ = ["grade_mcq"]
