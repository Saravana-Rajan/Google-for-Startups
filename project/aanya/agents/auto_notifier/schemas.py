"""Pydantic schemas for the Auto-Notifier agent.

Defines the structured payloads exchanged between the orchestrator
(coordinator), the LLM email drafter, the Jinja2 template engine, and the
SendGrid HTTP client. Keeping these as Pydantic models lets every callsite
validate untrusted input (e.g. a coordinator dict, an LLM JSON response)
through the same strict contract.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class NotificationContext(BaseModel):
    """Inputs required to compose and send a single candidate notification.

    Populated by the coordinator after a pipeline stage completes
    (MCQ scored, coding evaluated, interview verdict in, etc.). Optional
    fields are nullable because not every notification carries a score
    (e.g. a Day-1 welcome) or a next-round URL (e.g. a final rejection).
    """

    candidate_id: str = Field(description="Internal HireJays candidate identifier.")
    candidate_name: str = Field(description="Candidate full name as displayed in the email.")
    candidate_email: EmailStr = Field(description="Verified destination email address.")
    job_id: str = Field(description="Internal HireJays job identifier.")
    job_title: str = Field(description="Human-readable role title for the email subject.")
    company_name: str = Field(
        default="Acme Tech",
        description="Hiring company display name; defaults to the demo tenant.",
    )
    round_type: Literal["mcq", "coding", "tech1", "tech2", "hr"] | None = Field(
        default=None,
        description="Which pipeline round just completed.",
    )
    round_score: float | None = Field(
        default=None,
        description="Score (0-100) the candidate achieved in this round, when applicable.",
    )
    decision: (
        Literal[
            "shortlisted",
            "rejected",
            "interview_scheduled",
            "offer_released",
            "joining_confirmed",
        ]
        | None
    ) = Field(
        default=None,
        description="Verdict from the pipeline stage; drives template selection.",
    )
    next_round_url: str | None = Field(
        default=None,
        description="Deep link for the next stage (test URL, calendar invite, etc.).",
    )
    next_round_datetime: datetime | None = Field(
        default=None,
        description="Scheduled datetime for the next round, if any.",
    )
    interviewer_name: str | None = Field(
        default=None,
        description="Display name of the upcoming interviewer.",
    )
    extra_context: dict = Field(
        default_factory=dict,
        description="Free-form key-value pairs surfaced into the Jinja2 template.",
    )


class DraftedEmail(BaseModel):
    """A fully composed email ready to hand to a transport provider."""

    to: EmailStr = Field(description="Validated recipient address.")
    subject: str = Field(description="Subject line as sent.")
    html_body: str = Field(description="Rendered HTML body (Jinja2 output).")
    plain_body: str = Field(description="Plaintext fallback body.")
    decision: str = Field(
        description="Echo of NotificationContext.decision for downstream auditing.",
    )


class NotificationResult(BaseModel):
    """Outcome of a send attempt against the email transport."""

    sent: bool = Field(description="True if the provider accepted the message.")
    provider_message_id: str | None = Field(
        default=None,
        description="Provider message id (X-Message-Id from SendGrid) when available.",
    )
    provider_status: str = Field(
        description="Provider status string, e.g. '202 Accepted' or 'STUB_MODE'.",
    )
    sent_at: datetime = Field(description="Timestamp at which the send completed.")
    error_message: str | None = Field(
        default=None,
        description="Provider error string if the send failed.",
    )
