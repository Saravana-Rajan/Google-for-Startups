"""Pydantic schemas for the Offer Generator agent.

Defines the structured payloads exchanged between the HR negotiator (which
finalises the agreed compensation), the Gemini-backed prose drafter, the
PDF renderer, the storage client, the e-signature client, and the
auto-notifier. Keeping these as Pydantic models lets every callsite
validate untrusted input through the same strict contract.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class OfferContext(BaseModel):
    """Inputs required to generate one personalised offer letter.

    Populated by the coordinator after the HR round closes. Includes both
    the agreed compensation (``base_salary_lpa``, ``joining_bonus_lpa``,
    ``equity_units``) and qualitative ``interview_highlights`` that the
    prose drafter weaves into the personalised opening paragraph.
    """

    application_id: str = Field(description="Internal HireJays application identifier.")
    candidate_id: str = Field(description="Internal HireJays candidate identifier.")
    candidate_name: str = Field(description="Candidate full name as displayed in the letter.")
    candidate_email: EmailStr = Field(description="Verified destination email address.")
    job_id: str = Field(description="Internal HireJays job identifier.")
    job_title: str = Field(description="Human-readable role title.")
    company_name: str = Field(
        default="Acme Tech",
        description="Hiring company display name; defaults to the demo tenant.",
    )
    company_address: str = Field(
        default="Bengaluru, India",
        description="Registered company address printed on the letter.",
    )
    base_salary_lpa: float = Field(
        gt=0,
        description="Agreed annual base salary in INR Lakhs Per Annum.",
    )
    joining_bonus_lpa: float = Field(
        default=0.0,
        description="One-time joining bonus, expressed in INR Lakhs.",
    )
    equity_units: int = Field(
        default=0,
        description="Equity units (RSUs / ESOPs) granted at vesting commencement.",
    )
    joining_date: date = Field(description="Tentative joining date.")
    expiry_date: date = Field(
        description="Date by which the candidate must accept the offer.",
    )
    location: str = Field(description="Primary work location, e.g. 'Bengaluru (Hybrid)'.")
    employment_type: Literal["full_time", "contract", "internship"] = Field(
        default="full_time",
        description="Employment classification driving the legal boilerplate.",
    )
    notice_period_days: int = Field(
        default=60,
        ge=0,
        description="Notice period in days that the candidate must serve post-confirmation.",
    )
    perks: list[str] = Field(
        default_factory=list,
        description="Bulleted perks list, e.g. ['Health insurance', 'Stock options'].",
    )
    interview_highlights: list[str] = Field(
        default_factory=list,
        description=(
            "What stood out across the 5 interview rounds. Used by the LLM "
            "drafter to mention ONE specific strength in the personalised prose."
        ),
    )


class OfferLetter(BaseModel):
    """A fully composed offer letter, post PDF generation and e-sign request.

    The auto-notifier stores ``pdf_url`` and ``esign_url`` against the
    candidate record so the candidate can re-download the letter and the
    HR team can audit the e-sign envelope status.
    """

    id: str = Field(description="Generated offer identifier (uuid4).")
    application_id: str = Field(description="Source application identifier.")
    candidate_id: str = Field(description="Source candidate identifier.")
    job_id: str = Field(description="Source job identifier.")
    base_salary_lpa: float = Field(description="Agreed base salary, in INR LPA.")
    joining_bonus_lpa: float = Field(description="Joining bonus, in INR Lakhs.")
    equity_units: int = Field(description="Equity units granted.")
    joining_date: date = Field(description="Tentative joining date.")
    expiry_date: date = Field(description="Offer acceptance deadline.")
    pdf_url: str = Field(
        description="Where the rendered PDF lives (gs://, https://, or file://).",
    )
    esign_url: str | None = Field(
        default=None,
        description="DocuSign envelope URL (or stub URL in local dev).",
    )
    personalized_prose: str = Field(
        description="Gemini-drafted markdown body interpolated into the PDF.",
    )
    status: Literal[
        "draft",
        "sent",
        "viewed",
        "accepted",
        "rejected",
        "expired",
        "revoked",
    ] = Field(
        default="draft",
        description="Current envelope status; updated by DocuSign webhooks.",
    )
    sent_at: datetime | None = Field(
        default=None,
        description="When the e-sign envelope was dispatched to the candidate.",
    )
    accepted_at: datetime | None = Field(
        default=None,
        description="When the candidate completed the e-signature.",
    )
    created_at: datetime = Field(description="When this offer record was created.")


class OfferProse(BaseModel):
    """Structured slot-filling output produced by the prose drafter agent.

    The LLM populates the four prose blocks; the PDF renderer composes
    these around the deterministic compensation table so we get the best
    of both worlds: warm personalised copy and trustworthy numbers.
    """

    title: str = Field(description="Headline at the top of the offer letter.")
    opening: str = Field(
        description=(
            "Personalised opening paragraph (3-5 sentences). Mentions ONE "
            "specific thing from the interview that stood out."
        ),
    )
    closing: str = Field(
        description=(
            "Closing paragraph (2-3 sentences) that ends with the "
            "'Looking forward to having you on the team' line."
        ),
    )
    signature_block: str = Field(
        description="Signatory line, e.g. 'Warm regards, Talent Acquisition, Acme Tech'.",
    )
