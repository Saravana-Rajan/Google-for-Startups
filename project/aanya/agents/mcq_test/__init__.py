"""MCQ Test Engine package.

Generates and grades role-specific MCQ assessments. Exports:

  * :data:`mcq_test_agent`     -- ADK ``LlmAgent`` (structured output).
  * :func:`generate_mcq_test`  -- async helper wrapping a ``Runner``.
  * :func:`grade_mcq`          -- pure deterministic grader.
  * :class:`MCQQuestion`, :class:`MCQTest`, :class:`MCQResponse`,
    :class:`MCQResult` -- the four wire-level Pydantic schemas.
"""

from .agent import generate_mcq_test, mcq_test_agent, new_invocation_id
from .grader import grade_mcq
from .schemas import (
    MCQCategory,
    MCQDecision,
    MCQDifficulty,
    MCQQuestion,
    MCQResponse,
    MCQResult,
    MCQTest,
)

__all__ = [
    # Agent + helpers
    "mcq_test_agent",
    "generate_mcq_test",
    "grade_mcq",
    "new_invocation_id",
    # Schemas
    "MCQQuestion",
    "MCQTest",
    "MCQResponse",
    "MCQResult",
    # Literals
    "MCQDifficulty",
    "MCQCategory",
    "MCQDecision",
]
