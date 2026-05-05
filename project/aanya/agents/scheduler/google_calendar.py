"""Google Calendar adapter for the Scheduler agent.

This module wraps the slice of the Calendar API the scheduler needs
(``freebusy.query`` + ``events.insert`` with conference data) into a
small async surface. All public functions are ``async`` so they can
be awaited directly from the rest of the agent code; under the hood
the synchronous ``google-api-python-client`` calls are pushed onto
the default thread executor with :func:`asyncio.to_thread`.

Stub mode
---------
If neither the ``GOOGLE_APPLICATION_CREDENTIALS`` env var nor a user
OAuth token is available, every function falls back to a deterministic
synthetic response. This keeps unit tests offline and lets the demo
render a realistic-looking interview invite without hitting Google.

Auth precedence
---------------
1. Service account file pointed to by ``GOOGLE_APPLICATION_CREDENTIALS``
   (preferred for Cloud Run; supports domain-wide delegation).
2. OAuth user credentials in ``$AANYA_GCAL_TOKEN_FILE`` (local dev).
3. Stub mode — synthetic slots and event ids.
"""

from __future__ import annotations

import asyncio
import logging
import os
import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from .schemas import AvailabilityWindow, InterviewSlot, ScheduledInterview

logger = logging.getLogger(__name__)

# Google Calendar API scopes we actually need.
_CAL_SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/calendar.events",
]

_DEFAULT_TZ_NAME = "Asia/Kolkata"
_DEFAULT_BUSINESS_HOURS: tuple[time, time] = (time(9, 0), time(18, 0))
_STUB_MEET_LINK_PREFIX = "https://meet.google.com/stub-"


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------


def _have_service_account() -> bool:
    """Return True iff a service-account credentials file is configured."""
    path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    return bool(path) and os.path.isfile(path)


def _have_user_oauth_token() -> bool:
    """Return True iff an OAuth user token file is configured."""
    path = os.getenv("AANYA_GCAL_TOKEN_FILE")
    return bool(path) and os.path.isfile(path)


def _is_stub_mode() -> bool:
    """Return True when no Calendar credentials are available."""
    if os.getenv("AANYA_SCHEDULER_FORCE_STUB") == "1":
        return True
    return not (_have_service_account() or _have_user_oauth_token())


def _build_calendar_service() -> Any:
    """Construct a synchronous Calendar service client.

    Returns:
        A ``googleapiclient.discovery.Resource`` for the Calendar v3 API.

    Raises:
        RuntimeError: If neither credential source is available.
        ImportError: If the optional Google client libraries are missing.
    """
    try:
        from googleapiclient.discovery import build
    except ImportError as exc:  # pragma: no cover - import-time only
        raise ImportError(
            "google-api-python-client is required for live Calendar calls"
        ) from exc

    if _have_service_account():
        from google.oauth2 import service_account

        creds = service_account.Credentials.from_service_account_file(
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"],
            scopes=_CAL_SCOPES,
        )
        # Domain-wide delegation: impersonate the configured user.
        delegate = os.getenv("AANYA_GCAL_DELEGATED_USER")
        if delegate:
            creds = creds.with_subject(delegate)
        return build("calendar", "v3", credentials=creds, cache_discovery=False)

    if _have_user_oauth_token():
        from google.oauth2.credentials import Credentials

        creds = Credentials.from_authorized_user_file(
            os.environ["AANYA_GCAL_TOKEN_FILE"], _CAL_SCOPES
        )
        return build("calendar", "v3", credentials=creds, cache_discovery=False)

    raise RuntimeError(
        "no Google Calendar credentials configured; set "
        "GOOGLE_APPLICATION_CREDENTIALS or AANYA_GCAL_TOKEN_FILE"
    )


# ---------------------------------------------------------------------------
# Stub-mode helpers
# ---------------------------------------------------------------------------


def _next_business_day(start: date) -> date:
    """Return the next Mon-Fri date strictly after ``start``."""
    candidate = start + timedelta(days=1)
    while candidate.weekday() >= 5:  # 5 = Sat, 6 = Sun
        candidate += timedelta(days=1)
    return candidate


def _stub_window_for(
    user_email: str, from_dt: datetime, to_dt: datetime, tz: ZoneInfo
) -> AvailabilityWindow:
    """Synthesise a believable availability window for the demo.

    Each business day inside the range surfaces three free slots:
    11:00-12:00, 14:00-15:00, and 16:00-17:00 in the given tz.
    """
    slots: list[tuple[datetime, datetime]] = []
    cursor = from_dt.astimezone(tz).date()
    horizon = to_dt.astimezone(tz).date()
    while cursor <= horizon:
        if cursor.weekday() < 5:
            for hh in (11, 14, 16):
                start = datetime.combine(cursor, time(hh, 0), tzinfo=tz)
                end = start + timedelta(hours=1)
                if start >= from_dt.astimezone(tz) and end <= to_dt.astimezone(tz):
                    slots.append((start, end))
        cursor += timedelta(days=1)
    return AvailabilityWindow(user_email=user_email, available_slots=slots)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def get_availability(
    emails: list[str], from_dt: datetime, to_dt: datetime
) -> list[AvailabilityWindow]:
    """Query free-busy info for a set of users between two datetimes.

    Args:
        emails: Calendar account emails to query.
        from_dt: Start of the window (tz-aware).
        to_dt: End of the window (tz-aware), exclusive.

    Returns:
        One :class:`AvailabilityWindow` per email, in the same order
        as ``emails``. ``available_slots`` represents the *free* time
        (busy intervals are subtracted from the requested window).
    """
    if from_dt.tzinfo is None or to_dt.tzinfo is None:
        raise ValueError("from_dt and to_dt must be timezone-aware")
    if to_dt <= from_dt:
        raise ValueError("to_dt must be strictly after from_dt")

    tz = ZoneInfo(_DEFAULT_TZ_NAME)

    if _is_stub_mode():
        logger.info(
            "Calendar stub mode: synthesising availability for %d users", len(emails)
        )
        return [_stub_window_for(e, from_dt, to_dt, tz) for e in emails]

    return await asyncio.to_thread(_freebusy_blocking, emails, from_dt, to_dt)


def _freebusy_blocking(
    emails: list[str], from_dt: datetime, to_dt: datetime
) -> list[AvailabilityWindow]:
    """Synchronous helper that performs the actual Calendar API call."""
    service = _build_calendar_service()
    body = {
        "timeMin": from_dt.astimezone(timezone.utc).isoformat(),
        "timeMax": to_dt.astimezone(timezone.utc).isoformat(),
        "items": [{"id": e} for e in emails],
    }
    resp = service.freebusy().query(body=body).execute()
    calendars: dict[str, dict[str, Any]] = resp.get("calendars", {})

    windows: list[AvailabilityWindow] = []
    for email in emails:
        busy = calendars.get(email, {}).get("busy", [])
        free = _invert_busy(from_dt, to_dt, busy)
        windows.append(AvailabilityWindow(user_email=email, available_slots=free))
    return windows


def _invert_busy(
    from_dt: datetime,
    to_dt: datetime,
    busy: list[dict[str, str]],
) -> list[tuple[datetime, datetime]]:
    """Convert a list of busy intervals into the complementary free intervals."""
    cursor = from_dt
    free: list[tuple[datetime, datetime]] = []
    for blk in busy:
        b_start = datetime.fromisoformat(blk["start"].replace("Z", "+00:00"))
        b_end = datetime.fromisoformat(blk["end"].replace("Z", "+00:00"))
        if b_start > cursor:
            free.append((cursor, min(b_start, to_dt)))
        cursor = max(cursor, b_end)
        if cursor >= to_dt:
            break
    if cursor < to_dt:
        free.append((cursor, to_dt))
    return free


async def find_common_slot(
    emails: list[str],
    duration_minutes: int,
    deadline: date,
    business_hours: tuple[time, time] = _DEFAULT_BUSINESS_HOURS,
) -> InterviewSlot | None:
    """Find the earliest slot of ``duration_minutes`` that all users share.

    Walks every business day from tomorrow up to (and including)
    ``deadline``. For each day it intersects every user's availability
    window with the configured business hours and returns the first
    contiguous interval long enough to host the interview.

    Args:
        emails: All required attendees (interviewers + candidate).
        duration_minutes: How long the slot needs to be.
        deadline: Latest acceptable date (inclusive).
        business_hours: ``(start_time, end_time)`` constraint applied
            to every candidate slot. Defaults to ``09:00-18:00`` IST.

    Returns:
        The earliest qualifying :class:`InterviewSlot`, or ``None`` if
        no common window exists before the deadline.
    """
    if duration_minutes <= 0:
        raise ValueError("duration_minutes must be positive")
    if not emails:
        raise ValueError("at least one attendee email is required")

    tz = ZoneInfo(_DEFAULT_TZ_NAME)
    bh_start, bh_end = business_hours
    today = datetime.now(tz).date()

    if deadline < today:
        return None

    from_dt = datetime.combine(_next_business_day(today), bh_start, tzinfo=tz)
    to_dt = datetime.combine(deadline, bh_end, tzinfo=tz) + timedelta(minutes=1)

    if to_dt <= from_dt:
        return None

    windows = await get_availability(emails, from_dt, to_dt)
    if len(windows) != len(emails):
        return None

    # Walk day-by-day in tz; for each day intersect business hours
    # with each user's free intervals and look for a duration_minutes
    # contiguous run all users share.
    duration = timedelta(minutes=duration_minutes)
    cursor_day = from_dt.date()
    horizon = to_dt.date()
    while cursor_day <= horizon:
        if cursor_day.weekday() < 5:
            day_start = datetime.combine(cursor_day, bh_start, tzinfo=tz)
            day_end = datetime.combine(cursor_day, bh_end, tzinfo=tz)

            per_user_free = [
                _intersect_with_day(w.available_slots, day_start, day_end)
                for w in windows
            ]
            common = _intersect_many(per_user_free)
            for c_start, c_end in common:
                if c_end - c_start >= duration:
                    slot_end = c_start + duration
                    # Candidate is the *last* email in the request convention
                    # used by `schedule_interview`, but that's only enforced
                    # at the orchestration layer; here we simply use the
                    # first attendee as the interviewer-facing default and
                    # let the caller override candidate / interviewer split.
                    return InterviewSlot(
                        start_time=c_start,
                        end_time=slot_end,
                        duration_minutes=duration_minutes,
                        interviewer_emails=emails[:-1] if len(emails) > 1 else emails,
                        candidate_email=emails[-1],
                    )
        cursor_day += timedelta(days=1)
    return None


def _intersect_with_day(
    slots: list[tuple[datetime, datetime]],
    day_start: datetime,
    day_end: datetime,
) -> list[tuple[datetime, datetime]]:
    """Clip a free-interval list to a single day's business hours."""
    out: list[tuple[datetime, datetime]] = []
    for s, e in slots:
        c_start = max(s, day_start)
        c_end = min(e, day_end)
        if c_end > c_start:
            out.append((c_start, c_end))
    return out


def _intersect_many(
    per_user_free: list[list[tuple[datetime, datetime]]],
) -> list[tuple[datetime, datetime]]:
    """Intersect N lists of free intervals, returning common free time."""
    if not per_user_free:
        return []
    common = per_user_free[0]
    for other in per_user_free[1:]:
        common = _intersect_pair(common, other)
        if not common:
            return []
    return common


def _intersect_pair(
    a: list[tuple[datetime, datetime]],
    b: list[tuple[datetime, datetime]],
) -> list[tuple[datetime, datetime]]:
    """Intersect two sorted lists of (start, end) intervals."""
    out: list[tuple[datetime, datetime]] = []
    i = j = 0
    while i < len(a) and j < len(b):
        a_s, a_e = a[i]
        b_s, b_e = b[j]
        s = max(a_s, b_s)
        e = min(a_e, b_e)
        if e > s:
            out.append((s, e))
        if a_e < b_e:
            i += 1
        else:
            j += 1
    return out


async def create_event(
    slot: InterviewSlot,
    title: str,
    description: str,
    with_meet: bool = True,
) -> ScheduledInterview:
    """Create a Google Calendar event for an interview slot.

    Args:
        slot: The agreed slot (already validated against freebusy).
        title: Event summary placed on the invite.
        description: Event description / agenda.
        with_meet: When True, request Google Meet conferencing.

    Returns:
        A :class:`ScheduledInterview` populated with the resulting
        ``event_id``, ``calendar_link``, and (optional) ``meet_link``.
    """
    if _is_stub_mode():
        logger.info("Calendar stub mode: pretending to book %s", slot.start_time)
        stub_id = f"stub-{uuid.uuid4().hex[:12]}"
        meet = (
            f"{_STUB_MEET_LINK_PREFIX}{uuid.uuid4().hex[:10]}"
            if with_meet
            else None
        )
        return ScheduledInterview(
            event_id=stub_id,
            calendar_link=f"https://calendar.google.com/calendar/event?eid={stub_id}",
            meet_link=meet,
            start_time=slot.start_time,
            end_time=slot.end_time,
            interviewer_emails=slot.interviewer_emails,
            candidate_email=slot.candidate_email,
            title=title,
            description=description,
            timezone=_DEFAULT_TZ_NAME,
        )

    return await asyncio.to_thread(
        _create_event_blocking, slot, title, description, with_meet
    )


def _create_event_blocking(
    slot: InterviewSlot,
    title: str,
    description: str,
    with_meet: bool,
) -> ScheduledInterview:
    """Synchronous helper that performs the actual events.insert call."""
    service = _build_calendar_service()

    attendees = [{"email": e} for e in slot.interviewer_emails] + [
        {"email": slot.candidate_email}
    ]

    body: dict[str, Any] = {
        "summary": title,
        "description": description,
        "start": {
            "dateTime": slot.start_time.isoformat(),
            "timeZone": _DEFAULT_TZ_NAME,
        },
        "end": {
            "dateTime": slot.end_time.isoformat(),
            "timeZone": _DEFAULT_TZ_NAME,
        },
        "attendees": attendees,
        "reminders": {"useDefault": True},
    }
    if with_meet:
        body["conferenceData"] = {
            "createRequest": {
                "requestId": uuid.uuid4().hex,
                "conferenceSolutionKey": {"type": "hangoutsMeet"},
            }
        }

    organiser = (
        os.getenv("AANYA_GCAL_DELEGATED_USER")
        or (slot.interviewer_emails[0] if slot.interviewer_emails else "primary")
    )
    event = (
        service.events()
        .insert(
            calendarId=organiser,
            body=body,
            conferenceDataVersion=1 if with_meet else 0,
            sendUpdates="all",
        )
        .execute()
    )

    meet_link: str | None = None
    if with_meet:
        for entry in event.get("conferenceData", {}).get("entryPoints", []):
            if entry.get("entryPointType") == "video":
                meet_link = entry.get("uri")
                break

    return ScheduledInterview(
        event_id=event["id"],
        calendar_link=event.get("htmlLink", ""),
        meet_link=meet_link,
        start_time=slot.start_time,
        end_time=slot.end_time,
        interviewer_emails=slot.interviewer_emails,
        candidate_email=slot.candidate_email,
        title=title,
        description=description,
        timezone=_DEFAULT_TZ_NAME,
    )


__all__ = [
    "create_event",
    "find_common_slot",
    "get_availability",
]
