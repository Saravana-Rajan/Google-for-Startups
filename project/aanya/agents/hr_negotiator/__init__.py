"""HR + Salary Negotiator (Ananya) -- Round 5 of the HireJays funnel.

This package owns the ``type="hr"`` Round, in which Ananya conducts a
behavioural interview over a HeyGen Streaming Avatar and then
negotiates compensation live with the candidate using the four-branch
salary policy.

Public surface re-exported here so callers only need to import from
``agents.hr_negotiator``.
"""

from .agent import (
    behavioral_generator_agent,
    interviewer_runtime_agent,
    negotiator_agent,
    new_invocation_id,
    run_hr_round,
    scorer_agent,
)
from .heygen_client import (
    close_session,
    create_session,
    is_stub_mode,
    speak,
)
from .negotiation import negotiate_salary
from .schemas import (
    BehavioralCategory,
    BehavioralQuestion,
    BehavioralQuestionSet,
    BehavioralResponse,
    HRDecision,
    HRResult,
    HRSession,
    SalaryNegotiation,
)

__all__: list[str] = [
    # Agents + orchestrator
    "behavioral_generator_agent",
    "interviewer_runtime_agent",
    "negotiator_agent",
    "scorer_agent",
    "run_hr_round",
    "new_invocation_id",
    # Negotiation helper
    "negotiate_salary",
    # HeyGen client
    "create_session",
    "close_session",
    "speak",
    "is_stub_mode",
    # Schemas
    "BehavioralQuestion",
    "BehavioralQuestionSet",
    "BehavioralResponse",
    "SalaryNegotiation",
    "HRSession",
    "HRResult",
    # Literals
    "BehavioralCategory",
    "HRDecision",
]
