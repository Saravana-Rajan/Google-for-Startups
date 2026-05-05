"""Tech Interviewer 1 (Arjun) — Round 3 first technical screen.

Public surface:
  * :data:`question_generator_agent`  — produces the question set.
  * :data:`interviewer_runtime_agent` — live conversational brain.
  * :data:`scorer_agent`              — post-interview grader.
  * :func:`run_interview`             — end-to-end orchestration helper.
  * :mod:`heygen_client`              — async wrapper for the HeyGen
                                         Streaming Avatar v2 API
                                         (reused by Vikram/Ananya).
  * Schemas: :class:`InterviewQuestion`, :class:`InterviewQuestionSet`,
    :class:`CandidateResponse`, :class:`InterviewSession`,
    :class:`InterviewResult`.
  * Prompts: :data:`QUESTION_GENERATOR_SYSTEM_PROMPT`,
    :data:`INTERVIEWER_SYSTEM_PROMPT`, :data:`SCORER_SYSTEM_PROMPT`.
"""

from . import heygen_client
from .agent import (
    ARJUN_AVATAR_ID,
    ARJUN_VOICE_ID,
    interviewer_runtime_agent,
    question_generator_agent,
    run_interview,
    scorer_agent,
)
from .prompts import (
    INTERVIEWER_SYSTEM_PROMPT,
    QUESTION_GENERATOR_SYSTEM_PROMPT,
    SCORER_SYSTEM_PROMPT,
)
from .schemas import (
    CandidateResponse,
    InterviewQuestion,
    InterviewQuestionSet,
    InterviewResult,
    InterviewSession,
)

__all__ = [
    "ARJUN_AVATAR_ID",
    "ARJUN_VOICE_ID",
    "CandidateResponse",
    "INTERVIEWER_SYSTEM_PROMPT",
    "InterviewQuestion",
    "InterviewQuestionSet",
    "InterviewResult",
    "InterviewSession",
    "QUESTION_GENERATOR_SYSTEM_PROMPT",
    "SCORER_SYSTEM_PROMPT",
    "heygen_client",
    "interviewer_runtime_agent",
    "question_generator_agent",
    "run_interview",
    "scorer_agent",
]
