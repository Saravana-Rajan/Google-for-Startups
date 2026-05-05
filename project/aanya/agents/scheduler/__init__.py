"""Scheduler agent package.

Public surface:

* :func:`schedule_interview` - the orchestrator the coordinator calls.
* :data:`event_drafter_agent` - the ADK ``LlmAgent`` that drafts the
  warm calendar invite copy. May be ``None`` if google-adk is missing.
* :func:`schedule_interview_tool` - thin JSON-in / JSON-out wrapper
  for ADK-tool-driven flows.
* :func:`get_availability`, :func:`find_common_slot`,
  :func:`create_event` - the three Google Calendar primitives, useful
  for tests and direct callers.
* :class:`SchedulingRequest`, :class:`InterviewSlot`,
  :class:`ScheduledInterview`, :class:`AvailabilityWindow`,
  :class:`EventDraft` - the schema contracts.
"""

from .agent import (
    MODEL_NAME,
    EventDraft,
    event_drafter_agent,
    schedule_interview,
    schedule_interview_tool,
)
from .google_calendar import create_event, find_common_slot, get_availability
from .prompts import SCHEDULER_SYSTEM_PROMPT
from .schemas import (
    AvailabilityWindow,
    InterviewSlot,
    ScheduledInterview,
    SchedulingRequest,
)

__all__ = [
    "AvailabilityWindow",
    "EventDraft",
    "InterviewSlot",
    "MODEL_NAME",
    "SCHEDULER_SYSTEM_PROMPT",
    "ScheduledInterview",
    "SchedulingRequest",
    "create_event",
    "event_drafter_agent",
    "find_common_slot",
    "get_availability",
    "schedule_interview",
    "schedule_interview_tool",
]
