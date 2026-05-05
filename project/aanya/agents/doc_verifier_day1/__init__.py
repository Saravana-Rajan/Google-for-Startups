"""Document Verifier + Day-1 Briefer agent (HireJays agent #15).

The final stage in the HireJays pipeline. After offer acceptance and
asset assignment, this agent verifies the candidate's submitted Indian
KYC documents (Aadhar, PAN, bank passbook / cancelled cheque) using
Gemini multimodal, then composes a personalised "Welcome to Day 1"
briefing email and (optionally) dispatches it via the auto-notifier.

Public surface:
  * Verifier agents (one per Indian KYC doc type):
    :data:`aadhar_verifier_agent`,
    :data:`pan_verifier_agent`,
    :data:`bank_passbook_verifier_agent`.
  * Briefer agent: :data:`day1_briefer_agent`.
  * Convenience helpers: :func:`verify_document`,
    :func:`verify_all_required`, :func:`generate_day1_briefing`.
  * Schemas: :class:`DocType`, :class:`DocumentSubmission`,
    :class:`DocumentVerification`, :class:`DocumentVerificationResult`,
    :class:`Day1BriefingContext`, :class:`Day1Briefing`.
  * Prompts: :data:`AADHAR_VERIFIER_SYSTEM_PROMPT`,
    :data:`PAN_VERIFIER_SYSTEM_PROMPT`,
    :data:`BANK_PASSBOOK_VERIFIER_SYSTEM_PROMPT`,
    :data:`DAY1_BRIEFER_SYSTEM_PROMPT`.
"""

from .agent import (
    aadhar_verifier_agent,
    bank_passbook_verifier_agent,
    day1_briefer_agent,
    generate_day1_briefing,
    pan_verifier_agent,
    verify_all_required,
    verify_document,
)
from .prompts import (
    AADHAR_VERIFIER_SYSTEM_PROMPT,
    BANK_PASSBOOK_VERIFIER_SYSTEM_PROMPT,
    DAY1_BRIEFER_SYSTEM_PROMPT,
    PAN_VERIFIER_SYSTEM_PROMPT,
)
from .schemas import (
    Day1Briefing,
    Day1BriefingContext,
    DocType,
    DocumentSubmission,
    DocumentVerification,
    DocumentVerificationResult,
)

__all__ = [
    # Prompts
    "AADHAR_VERIFIER_SYSTEM_PROMPT",
    "BANK_PASSBOOK_VERIFIER_SYSTEM_PROMPT",
    "DAY1_BRIEFER_SYSTEM_PROMPT",
    "PAN_VERIFIER_SYSTEM_PROMPT",
    # Schemas
    "Day1Briefing",
    "Day1BriefingContext",
    "DocType",
    "DocumentSubmission",
    "DocumentVerification",
    "DocumentVerificationResult",
    # Agents
    "aadhar_verifier_agent",
    "bank_passbook_verifier_agent",
    "day1_briefer_agent",
    "pan_verifier_agent",
    # Helpers
    "generate_day1_briefing",
    "verify_all_required",
    "verify_document",
]
