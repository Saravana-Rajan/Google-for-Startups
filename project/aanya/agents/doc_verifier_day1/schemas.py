"""Pydantic schemas for the Document Verifier + Day-1 Briefer agent.

Defines the structured payloads exchanged between the document verifier
sub-agents (one per Indian KYC document type), the multimodal Gemini
inspector, the aggregate verification result, and the Day-1 welcome
briefing generator. Strict typing on every boundary so coordinator dicts
and LLM JSON responses are validated through the same contract.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

# ---------------------------------------------------------------------------
# Document types
# ---------------------------------------------------------------------------

DocType = Literal[
    "aadhar",
    "pan",
    "bank_passbook",
    "cancelled_cheque",
    "photo",
    "education_cert",
    "experience_letter",
]
"""Closed set of document categories accepted by the Day-1 verifier."""


# ---------------------------------------------------------------------------
# Submission and per-document verification
# ---------------------------------------------------------------------------


class DocumentSubmission(BaseModel):
    """A single document the candidate has uploaded for Day-1 verification.

    The raw ``file_bytes`` are passed straight to Gemini multimodal as
    ``inline_data``; no on-disk staging is required.

    Attributes:
        candidate_id: Internal HireJays candidate identifier.
        type: Which kind of document this is.
        file_bytes: Raw file content (image or PDF).
        file_name: Original upload filename, surfaced in audit logs.
        mime_type: One of ``image/jpeg``, ``image/png``, ``application/pdf``.
    """

    candidate_id: str = Field(description="Internal HireJays candidate identifier.")
    type: DocType = Field(description="Document category.")
    file_bytes: bytes = Field(description="Raw file content.")
    file_name: str = Field(description="Original upload filename.")
    mime_type: str = Field(description="MIME type of the upload.")


class DocumentVerification(BaseModel):
    """Result of Gemini-driven verification for a single document.

    Returned by the per-document verifier ADK agents. ``extracted_fields``
    is intentionally a free-form ``dict`` because the shape varies per
    document (Aadhar has a 12-digit number + DOB; PAN has a 10-character
    alphanumeric; bank passbook has IFSC + account number).

    Attributes:
        candidate_id: Internal HireJays candidate identifier.
        type: Document category that was inspected.
        verified: True if the document passed all integrity checks.
        confidence: Model confidence in the verdict, in ``[0, 1]``.
        extracted_fields: Document-specific key/value pairs (see prompt
            docs for the per-type shape).
        warnings: Non-fatal observations (low-resolution image, partial
            occlusion, etc.).
        rejection_reason: Human-readable failure reason when
            ``verified=False``; ``None`` otherwise.
        verified_at: UTC timestamp of the verification.
    """

    candidate_id: str
    type: DocType
    verified: bool
    confidence: float = Field(ge=0, le=1)
    extracted_fields: dict
    warnings: list[str] = Field(default_factory=list)
    rejection_reason: str | None = None
    verified_at: datetime


class DocumentVerificationResult(BaseModel):
    """Aggregate verification result for a candidate's whole submission set.

    The required Indian KYC bundle is Aadhar + PAN + (bank passbook OR
    cancelled cheque). Education certificates, experience letters, and
    passport photos are optional supplementary documents.

    Attributes:
        candidate_id: Internal HireJays candidate identifier.
        submissions_processed: Total number of submissions inspected.
        verifications: Per-document verification results.
        all_required_present: True iff every required document type was
            both submitted AND verified.
        missing_required: Required document types that were not submitted
            (or were submitted but failed verification).
        overall_status: ``all_verified`` only when every required document
            verified cleanly; ``some_failed`` when required documents are
            present but at least one failed verification; ``missing_docs``
            when at least one required document type is missing entirely.
    """

    candidate_id: str
    submissions_processed: int
    verifications: list[DocumentVerification]
    all_required_present: bool
    missing_required: list[DocType] = Field(default_factory=list)
    overall_status: Literal["all_verified", "some_failed", "missing_docs"]


# ---------------------------------------------------------------------------
# Day-1 briefing
# ---------------------------------------------------------------------------


class Day1BriefingContext(BaseModel):
    """Inputs the Day-1 briefer needs to compose a personalised welcome.

    Mirrors the variables consumed by the
    :file:`auto_notifier/templates/welcome_day_1.html` template, plus a
    handful of richer fields (schedule blocks, buddy contact, parking)
    so the LLM polish pass has more to work with.

    Attributes:
        candidate_id: Internal HireJays candidate identifier.
        candidate_name: Full name as displayed in the email.
        candidate_email: Verified destination address.
        role_title: Human-readable role title.
        company_name: Hiring company display name.
        office_address: Reporting address printed in the email.
        reporting_time: Local time string (e.g. ``"9:30 AM IST"``).
        dress_code: Free-form dress-code description.
        buddy_name: HR / engineering buddy assigned to the candidate.
        buddy_email: Buddy's email address.
        schedule_blocks: Ordered list of ``{time, title, description}``
            dicts describing the Day-1 timetable.
        things_to_bring: Items the candidate must carry (originals and
            copies for HR onboarding).
        parking_info: Optional parking guidance for those driving in.
        contact_for_help: Phone number to call if something goes wrong on
            the way to the office.
        joining_date: The actual Day-1 calendar date.
    """

    candidate_id: str
    candidate_name: str
    candidate_email: EmailStr
    role_title: str
    company_name: str = "Acme Tech"
    office_address: str
    reporting_time: str = "9:30 AM IST"
    dress_code: str = "Smart casual"
    buddy_name: str
    buddy_email: EmailStr
    schedule_blocks: list[dict]
    things_to_bring: list[str] = Field(
        default_factory=lambda: [
            "Laptop bag",
            "Government ID",
            "Education certificates (originals + copies)",
            "Bank account details",
            "Pan card",
        ]
    )
    parking_info: str | None = None
    contact_for_help: str
    joining_date: date


class Day1Briefing(BaseModel):
    """The composed Day-1 briefing email plus delivery state.

    Returned by :func:`generate_day1_briefing`. ``email_html`` and
    ``email_plain`` are produced by the LLM; ``sent`` and ``sent_at``
    reflect whether the auto-notifier was asked to actually deliver the
    email.

    Attributes:
        candidate_id: Internal HireJays candidate identifier.
        context: The original :class:`Day1BriefingContext` used to compose
            the briefing (kept for auditability).
        email_html: Rendered HTML body of the briefing email.
        email_plain: Plaintext fallback of the briefing email.
        sent: True if the email was dispatched via the auto-notifier.
        sent_at: UTC timestamp of dispatch when ``sent`` is True; else
            ``None``.
    """

    candidate_id: str
    context: Day1BriefingContext
    email_html: str
    email_plain: str
    sent: bool
    sent_at: datetime | None = None
