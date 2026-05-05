"""Pydantic schemas for the cheat detector agent.

These schemas form the wire contract between the browser-side trackers
(``frontend/lib/cheat-detection/*``), the backend ``/api/cheat/*`` HTTP
endpoints, and the ADK agent that performs multimodal webcam analysis.

Every event collected during an MCQ or coding round is normalized into a
``CheatEvent`` and every webcam frame analysed by Gemini is returned as a
``WebcamFrameAnalysis``. The aggregation pipeline then folds both signal
types into a list of ``CheatFlag`` objects wrapped inside a single
``CheatAnalysisReport`` that the coordinator uses for HITL decisions.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# Type alias re-used by both ``CheatEvent`` and ``CheatFlag`` so the
# backend, frontend and downstream coordinator stay in lock-step.
CheatEventType = Literal[
    "tab_switch",
    "window_blur",
    "fullscreen_exit",
    "copy_detected",
    "paste_detected",
    "right_click",
    "dev_tools_open",
    "unusual_typing_burst",
    "face_not_visible",
    "multiple_faces",
    "no_audio_detected",
]

Severity = Literal["low", "medium", "high"]
Recommendation = Literal["allow", "review_manually", "disqualify"]


class CheatEvent(BaseModel):
    """A single suspicious signal observed during an active test round.

    Emitted by browser-side trackers (visibility, copy/paste, typing,
    fullscreen, devtools) and by backend webcam analysis. The
    ``round_id`` + ``candidate_id`` pair uniquely scopes the event to a
    candidate's attempt; ``details`` is a free-form bag for tracker-
    specific metadata (e.g. hidden duration in milliseconds).
    """

    type: CheatEventType
    timestamp: datetime
    round_id: str
    candidate_id: str
    details: dict = Field(default_factory=dict)


class WebcamFrameAnalysis(BaseModel):
    """Structured output of the Gemini multimodal webcam analyser.

    The agent returns one instance per analysed frame. ``face_count`` of
    ``0`` indicates the candidate has stepped away or is hiding; ``2`` or
    more is a strong cheating signal (someone else is in the room).
    ``likely_same_person`` compares against the previous frame's identity
    to catch handoffs mid-test.
    """

    face_visible: bool
    face_count: int = Field(ge=0, description="0, 1, or 2+")
    likely_same_person: bool | None = Field(
        default=None,
        description="None when there is no previous frame to compare against.",
    )
    suspicious_objects: list[str] = Field(
        default_factory=list,
        description="Detected props such as 'phone', 'second_screen', 'another_person'.",
    )
    confidence: float = Field(ge=0, le=1)


class CheatFlag(BaseModel):
    """A graded cheating signal ready for human review.

    A ``CheatFlag`` is the post-processed, severity-tagged form of one or
    more ``CheatEvent`` instances. ``evidence_url`` points at a stored
    webcam snapshot or screenshot for HITL adjudication.
    """

    round_id: str
    candidate_id: str
    type: str
    severity: Severity
    timestamp: datetime
    evidence_url: str | None = None
    raw_data: dict = Field(default_factory=dict)


class CheatAnalysisReport(BaseModel):
    """Final, candidate-level cheating verdict for one test round.

    Consumed by the coordinator to decide whether to advance the
    candidate (``allow``), pause for a recruiter to review
    (``review_manually``), or end the application (``disqualify``).
    """

    round_id: str
    candidate_id: str
    total_events: int
    flags: list[CheatFlag]
    overall_risk: Severity
    summary: str = Field(description="1-2 sentence human-readable summary.")
    recommendation: Recommendation


__all__ = [
    "CheatEventType",
    "Severity",
    "Recommendation",
    "CheatEvent",
    "WebcamFrameAnalysis",
    "CheatFlag",
    "CheatAnalysisReport",
]
