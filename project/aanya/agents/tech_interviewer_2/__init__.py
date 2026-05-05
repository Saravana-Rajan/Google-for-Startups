"""Tech Interviewer 2 (Vikram) agent package — HireJays Round 4.

Vikram is HireJays' second technical interviewer. He runs Round 4 (system
design / architecture / scalability / trade-offs) immediately after Arjun's
Round 3 coding interview. The persona is sharp, slightly intense, Indian
English with a lower-pitched voice; ops can override the avatar/voice via
the ``HEYGEN_AVATAR_VIKRAM`` / ``VOICE_ID_VIKRAM`` env vars.

This package exports:

* ADK leaf agents:
    * :data:`question_generator_agent` — plans the question set.
    * :data:`interviewer_runtime_agent` — drives the live HeyGen
      conversation in Vikram's persona.
    * :data:`scorer_agent` — grades the resulting transcript.
* Convenience helpers:
    * :func:`generate_question_set`
    * :func:`score_transcript`
    * :func:`run_interview` — end-to-end glue used by the orchestrator.
* Pydantic schemas:
    * :class:`InterviewQuestion`, :class:`InterviewQuestionSet`
    * :class:`InterviewTurn`, :class:`InterviewTranscript`
    * :class:`PerQuestionScore`, :class:`InterviewResult`
* HeyGen transport:
    * :class:`HeyGenClient`, :class:`HeyGenSession`,
      :class:`HeyGenClientError`.
"""

from .agent import (
    generate_question_set,
    interviewer_runtime_agent,
    new_invocation_id,
    question_generator_agent,
    run_interview,
    score_transcript,
    scorer_agent,
)
from .heygen_client import HeyGenClient, HeyGenClientError, HeyGenSession
from .schemas import (
    InterviewQuestion,
    InterviewQuestionSet,
    InterviewResult,
    InterviewTranscript,
    InterviewTurn,
    PerQuestionScore,
)

__all__ = [
    # Agents
    "question_generator_agent",
    "interviewer_runtime_agent",
    "scorer_agent",
    # Helpers
    "generate_question_set",
    "score_transcript",
    "run_interview",
    "new_invocation_id",
    # Schemas
    "InterviewQuestion",
    "InterviewQuestionSet",
    "InterviewTurn",
    "InterviewTranscript",
    "PerQuestionScore",
    "InterviewResult",
    # HeyGen
    "HeyGenClient",
    "HeyGenSession",
    "HeyGenClientError",
]
