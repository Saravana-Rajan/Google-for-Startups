"""Pydantic schemas for the Scheduler agent.

These models are the contract between the coordinator (which knows
*who* to schedule), the Google Calendar adapter (which knows *when*
people are free), and the LLM event drafter (which produces the
warm, professional title and description placed on the invite).

All datetime fields are timezone-aware; callers that pass naive
``datetime`` objects will be rejected by the Pydantic validator.
The default project timezone is ``Asia/Kolkata``.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


class AvailabilityWindow(BaseModel):
    """Free-busy availability for a single person over a time range.

    Attributes:
        user_email: The Calendar account whose availability is reported.
        available_slots: Inclusive (start, end) pairs that are *free*.
            The list is expected to be sorted ascending by start time.
    """

    user_email: EmailStr = Field(
        description="Email of the Calendar owner this window belongs to.",
    )
    available_slots: list[tuple[datetime, datetime]] = Field(
        default_factory=list,
        description="List of (start, end) tz-aware datetimes the person is free.",
    )

    @field_validator("available_slots")
    @classmethod
    def _slots_must_be_tz_aware(
        cls, slots: list[tuple[datetime, datetime]]
    ) -> list[tuple[datetime, datetime]]:
        """Reject naive datetimes; every slot edge needs a tzinfo."""
        for start, end in slots:
            if start.tzinfo is None or end.tzinfo is None:
                raise ValueError("availability slots must be timezone-aware")
            if end <= start:
                raise ValueError("availability slot end must be after start")
        return slots


class InterviewSlot(BaseModel):
    """A concrete interview slot agreed across all participants.

    This is the input to the calendar event creation step. By the time
    the scheduler emits an :class:`InterviewSlot` the slot has already
    been validated against everyone's freebusy.
    """

    start_time: datetime = Field(description="Slot start (tz-aware).")
    end_time: datetime = Field(description="Slot end (tz-aware).")
    duration_minutes: int = Field(
        gt=0,
        description="Duration of the slot in minutes; must match end-start.",
    )
    interviewer_emails: list[EmailStr] = Field(
        description="Internal interviewer accounts that will attend.",
    )
    candidate_email: EmailStr = Field(
        description="Candidate email that will receive the invite.",
    )

    @field_validator("start_time", "end_time")
    @classmethod
    def _must_be_tz_aware(cls, value: datetime) -> datetime:
        """Slot edges must carry a tzinfo so the Calendar API can normalise."""
        if value.tzinfo is None:
            raise ValueError("interview slot datetimes must be timezone-aware")
        return value


class ScheduledInterview(BaseModel):
    """The booked interview as returned by Google Calendar.

    This object is what downstream agents (auto_notifier, coordinator)
    consume to render emails and update Firestore. The ``meet_link``
    is optional because not every booking requires Google Meet (and
    in stub mode we still want a realistic-looking value for demos).
    """

    event_id: str = Field(description="Google Calendar event id (or stub id).")
    calendar_link: str = Field(
        description="HTML link to the event on the interviewer's calendar.",
    )
    meet_link: str | None = Field(
        default=None,
        description="Google Meet conference URL when conferencing was added.",
    )
    start_time: datetime = Field(description="Confirmed start (tz-aware).")
    end_time: datetime = Field(description="Confirmed end (tz-aware).")
    interviewer_emails: list[EmailStr] = Field(
        description="Interviewer attendees as written to the event.",
    )
    candidate_email: EmailStr = Field(
        description="Candidate attendee as written to the event.",
    )
    title: str = Field(description="Final event title placed on the invite.")
    description: str = Field(description="Final event description / agenda.")
    timezone: str = Field(
        default="Asia/Kolkata",
        description="IANA timezone the event was created in.",
    )


class SchedulingRequest(BaseModel):
    """Inbound request the coordinator hands to the scheduler.

    Attributes:
        candidate_email: Candidate Gmail / corporate address.
        candidate_name: Candidate display name (used in the invite title).
        interviewer_emails: One or more interviewer Calendar accounts.
        duration_minutes: Length of the interview, defaults to 60 minutes.
        deadline_date: Latest acceptable date for the interview.
        preferred_timezone: IANA timezone for the booked event.
        interview_round: Which round (tech1, tech2, hr) is being booked.
        title: Recruiter-supplied default title; the LLM may improve it.
        description: Recruiter-supplied default description / agenda.
        require_meet_link: When True, attach a Google Meet conference.
    """

    candidate_email: EmailStr
    candidate_name: str
    interviewer_emails: list[EmailStr] = Field(min_length=1)
    duration_minutes: int = Field(default=60, gt=0)
    deadline_date: date
    preferred_timezone: str = "Asia/Kolkata"
    interview_round: Literal["tech1", "tech2", "hr"]
    title: str
    description: str
    require_meet_link: bool = True


__all__ = [
    "AvailabilityWindow",
    "InterviewSlot",
    "ScheduledInterview",
    "SchedulingRequest",
]
