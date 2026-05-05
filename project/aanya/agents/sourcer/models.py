"""Pydantic models for the Multi-Source Sourcer agent.

The :class:`Candidate` model is the canonical schema for a candidate
sourced by any of the four channels (LinkedIn, Naukri, Email, GitHub).
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, EmailStr, Field

CandidateSource = Literal["linkedin", "naukri", "email", "github"]


class Candidate(BaseModel):
    """A candidate aggregated from one of the sourcing channels.

    Attributes:
        name: Full display name of the candidate.
        email: Best-known email address. ``None`` if not available
            (some GitHub profiles, for example, hide it).
        phone: E.164-style phone number, optional.
        source: Which sub-sourcer surfaced this record.
        profile_url: URL to the candidate's public profile (LinkedIn,
            Naukri, GitHub) or ``None`` for email applications.
        resume_url: URL or GCS path to a resume artifact, when one is
            attached or extractable.
        headline: A short one-liner (current title or summary).
        location: Free-text location string from the source.
        skills: Skill keywords surfaced by the source.
        experience_years: Total years of experience, when known.
        raw_data: Verbatim source-specific payload, kept for downstream
            agents that may want to re-parse or score it.
    """

    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    source: CandidateSource
    profile_url: Optional[str] = None
    resume_url: Optional[str] = None
    headline: Optional[str] = None
    location: Optional[str] = None
    skills: list[str] = Field(default_factory=list)
    experience_years: Optional[float] = None
    raw_data: dict[str, Any] = Field(default_factory=dict)

    def filled_field_count(self) -> int:
        """Return the number of populated (non-empty) fields.

        Used by the dedup merger to decide which of two duplicate
        records to keep as the primary.
        """
        count = 0
        for field in (
            self.email,
            self.phone,
            self.profile_url,
            self.resume_url,
            self.headline,
            self.location,
            self.experience_years,
        ):
            if field is not None and field != "":
                count += 1
        if self.skills:
            count += 1
        if self.raw_data:
            count += 1
        return count
