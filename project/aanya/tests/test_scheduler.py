"""Unit tests for the Scheduler agent.

Every test runs in stub mode (no ``GOOGLE_APPLICATION_CREDENTIALS``)
so there are zero live Calendar API calls. The single live-Calendar
test is skipped unless real credentials are wired in.
"""

from __future__ import annotations

import json
import os
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from aanya.agents.scheduler import (
    AvailabilityWindow,
    EventDraft,
    InterviewSlot,
    ScheduledInterview,
    SchedulingRequest,
    create_event,
    event_drafter_agent,
    find_common_slot,
    get_availability,
    schedule_interview,
    schedule_interview_tool,
)

IST = ZoneInfo("Asia/Kolkata")


@pytest.fixture(autouse=True)
def _force_stub_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """Belt-and-braces: ensure every test runs in Calendar stub mode."""
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    monkeypatch.delenv("AANYA_GCAL_TOKEN_FILE", raising=False)
    monkeypatch.setenv("AANYA_SCHEDULER_FORCE_STUB", "1")


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------


def test_scheduling_request_requires_at_least_one_interviewer() -> None:
    """SchedulingRequest must have at least one interviewer email."""
    with pytest.raises(ValueError):
        SchedulingRequest(
            candidate_email="cand@example.com",
            candidate_name="Cand",
            interviewer_emails=[],
            deadline_date=date.today() + timedelta(days=7),
            interview_round="tech1",
            title="Senior Python Engineer",
            description="Tech round 1",
        )


def test_interview_slot_requires_tz_aware_datetimes() -> None:
    """InterviewSlot must reject naive datetimes."""
    naive_start = datetime(2026, 5, 6, 11, 0)  # no tzinfo
    naive_end = datetime(2026, 5, 6, 12, 0)
    with pytest.raises(ValueError):
        InterviewSlot(
            start_time=naive_start,
            end_time=naive_end,
            duration_minutes=60,
            interviewer_emails=["a@example.com"],
            candidate_email="cand@example.com",
        )


def test_availability_window_rejects_naive_slots() -> None:
    """AvailabilityWindow.available_slots must be tz-aware."""
    with pytest.raises(ValueError):
        AvailabilityWindow(
            user_email="a@example.com",
            available_slots=[(datetime(2026, 5, 6, 11, 0), datetime(2026, 5, 6, 12, 0))],
        )


def test_event_draft_requires_at_least_one_bullet() -> None:
    """EventDraft must include at least one agenda bullet."""
    with pytest.raises(ValueError):
        EventDraft(title="t", description="d", agenda_bullets=[])


# ---------------------------------------------------------------------------
# Stub mode - get_availability + find_common_slot
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_availability_stub_returns_business_day_slots() -> None:
    """Stub mode should surface 11/14/16 slots on every business day."""
    today = datetime.now(IST).date()
    from_dt = datetime.combine(today, time(0, 0), tzinfo=IST)
    to_dt = from_dt + timedelta(days=10)

    windows = await get_availability(
        ["alice@example.com", "bob@example.com"], from_dt, to_dt
    )
    assert len(windows) == 2
    assert all(isinstance(w, AvailabilityWindow) for w in windows)
    assert all(w.available_slots for w in windows)
    # Every stub slot must be inside business hours.
    for w in windows:
        for s, e in w.available_slots:
            assert s.tzinfo is not None
            assert e.tzinfo is not None
            assert s.hour in (11, 14, 16)


@pytest.mark.asyncio
async def test_find_common_slot_stub_returns_synthetic_slot() -> None:
    """Stub mode should return a real-looking 60min slot before the deadline."""
    deadline = (datetime.now(IST) + timedelta(days=14)).date()
    slot = await find_common_slot(
        emails=["interviewer@example.com", "candidate@example.com"],
        duration_minutes=60,
        deadline=deadline,
    )
    assert slot is not None
    assert isinstance(slot, InterviewSlot)
    assert slot.duration_minutes == 60
    assert (slot.end_time - slot.start_time).total_seconds() == 60 * 60
    # First mutually-available slot in stub mode is 11:00 IST on the next
    # business day (Mon-Fri after today).
    assert slot.start_time.tzinfo is not None
    assert slot.start_time.astimezone(IST).hour == 11
    assert slot.start_time.date() > datetime.now(IST).date()
    assert slot.start_time.date().weekday() < 5


@pytest.mark.asyncio
async def test_find_common_slot_respects_business_hours() -> None:
    """Custom business hours window restricts the candidate slot range."""
    deadline = (datetime.now(IST) + timedelta(days=7)).date()
    slot = await find_common_slot(
        emails=["a@example.com", "b@example.com"],
        duration_minutes=30,
        deadline=deadline,
        business_hours=(time(15, 0), time(17, 0)),
    )
    assert slot is not None
    assert slot.start_time.astimezone(IST).hour >= 15
    assert slot.end_time.astimezone(IST).hour <= 17


@pytest.mark.asyncio
async def test_find_common_slot_returns_none_if_deadline_in_past() -> None:
    """A deadline before today should yield no slot."""
    yesterday = (datetime.now(IST) - timedelta(days=1)).date()
    slot = await find_common_slot(
        emails=["a@example.com", "b@example.com"],
        duration_minutes=60,
        deadline=yesterday,
    )
    assert slot is None


# ---------------------------------------------------------------------------
# Stub mode - create_event
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_event_stub_returns_fake_event() -> None:
    """Stub mode should return a deterministic ScheduledInterview with a Meet link."""
    start = datetime.now(IST).replace(microsecond=0) + timedelta(days=1, hours=2)
    slot = InterviewSlot(
        start_time=start,
        end_time=start + timedelta(minutes=60),
        duration_minutes=60,
        interviewer_emails=["interviewer@example.com"],
        candidate_email="candidate@example.com",
    )
    booked = await create_event(
        slot=slot,
        title="Technical Round 1 - Cand - Senior Python Engineer",
        description="Round 1 agenda goes here.",
        with_meet=True,
    )
    assert isinstance(booked, ScheduledInterview)
    assert booked.event_id.startswith("stub-")
    assert booked.calendar_link.startswith("https://calendar.google.com/")
    assert booked.meet_link is not None
    assert booked.meet_link.startswith("https://meet.google.com/")
    assert booked.start_time == slot.start_time
    assert booked.timezone == "Asia/Kolkata"


@pytest.mark.asyncio
async def test_create_event_stub_can_skip_meet_link() -> None:
    """When ``with_meet=False`` no Meet URL should be attached."""
    start = datetime.now(IST).replace(microsecond=0) + timedelta(days=1, hours=2)
    slot = InterviewSlot(
        start_time=start,
        end_time=start + timedelta(minutes=30),
        duration_minutes=30,
        interviewer_emails=["interviewer@example.com"],
        candidate_email="candidate@example.com",
    )
    booked = await create_event(
        slot=slot,
        title="HR Round - Cand - Senior Python Engineer",
        description="HR chat.",
        with_meet=False,
    )
    assert booked.meet_link is None


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_schedule_interview_end_to_end_stub() -> None:
    """End-to-end stub run: returns a fully booked ScheduledInterview."""
    req = SchedulingRequest(
        candidate_email="candidate@example.com",
        candidate_name="Priya Sharma",
        interviewer_emails=[
            "interviewer1@example.com",
            "interviewer2@example.com",
        ],
        duration_minutes=60,
        deadline_date=(datetime.now(IST) + timedelta(days=7)).date(),
        interview_round="tech1",
        title="Senior Python Engineer",
        description="Round 1 covers DSA + a project deep-dive.",
        require_meet_link=True,
    )

    booked = await schedule_interview(req)

    assert isinstance(booked, ScheduledInterview)
    assert booked.candidate_email == req.candidate_email
    assert booked.interviewer_emails == req.interviewer_emails
    assert booked.meet_link is not None
    assert "Technical Round 1" in booked.title
    assert "Priya Sharma" in booked.title
    # First name appears in the warm intro.
    assert "Priya" in booked.description


@pytest.mark.asyncio
async def test_schedule_interview_raises_when_no_slot() -> None:
    """If the deadline is before today the orchestrator must error out."""
    req = SchedulingRequest(
        candidate_email="candidate@example.com",
        candidate_name="Cand",
        interviewer_emails=["interviewer@example.com"],
        deadline_date=(datetime.now(IST) - timedelta(days=2)).date(),
        interview_round="hr",
        title="Senior Python Engineer",
        description="HR",
    )
    with pytest.raises(RuntimeError):
        await schedule_interview(req)


@pytest.mark.asyncio
async def test_schedule_interview_tool_returns_json() -> None:
    """The ADK tool wrapper should return a JSON-serialised ScheduledInterview."""
    req = SchedulingRequest(
        candidate_email="candidate@example.com",
        candidate_name="Cand",
        interviewer_emails=["interviewer@example.com"],
        deadline_date=(datetime.now(IST) + timedelta(days=5)).date(),
        interview_round="tech2",
        title="Senior Python Engineer",
        description="System design round.",
    )
    raw = await schedule_interview_tool(req.model_dump_json())
    payload = json.loads(raw)
    assert "event_id" in payload
    assert payload["candidate_email"] == "candidate@example.com"
    assert payload["meet_link"].startswith("https://meet.google.com/")


@pytest.mark.asyncio
async def test_schedule_interview_tool_handles_invalid_payload() -> None:
    """Malformed JSON in must surface as a structured error envelope."""
    raw = await schedule_interview_tool("not-json")
    assert "error" in json.loads(raw)


# ---------------------------------------------------------------------------
# ADK agent wiring
# ---------------------------------------------------------------------------


def test_event_drafter_agent_exposed() -> None:
    """The ADK event drafter must be instantiated when google-adk is installed."""
    if event_drafter_agent is None:
        pytest.skip("google-adk not installed in this environment")
    assert event_drafter_agent.name == "scheduler_event_drafter"
    assert event_drafter_agent.model == "gemini-2.5-flash"
    assert event_drafter_agent.output_schema is EventDraft


# ---------------------------------------------------------------------------
# Live-Calendar smoke test (skipped by default)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not os.getenv("AANYA_RUN_LIVE_CAL_TESTS"),
    reason="set AANYA_RUN_LIVE_CAL_TESTS=1 with real Google credentials to run",
)
@pytest.mark.asyncio
async def test_create_event_live() -> None:  # pragma: no cover - opt-in only
    """Live-Calendar smoke test, opt-in via AANYA_RUN_LIVE_CAL_TESTS=1."""
    # NOTE: this test really hits the Google Calendar API. Only run it
    # against a throwaway test account.
    os.environ.pop("AANYA_SCHEDULER_FORCE_STUB", None)
    start = datetime.now(IST).replace(microsecond=0) + timedelta(days=1, hours=4)
    slot = InterviewSlot(
        start_time=start,
        end_time=start + timedelta(minutes=30),
        duration_minutes=30,
        interviewer_emails=[os.environ["AANYA_LIVE_INTERVIEWER_EMAIL"]],
        candidate_email=os.environ["AANYA_LIVE_CANDIDATE_EMAIL"],
    )
    booked = await create_event(
        slot=slot,
        title="HireJays live smoke test",
        description="Automated live-Calendar smoke test.",
        with_meet=True,
    )
    assert booked.event_id
    assert booked.meet_link
