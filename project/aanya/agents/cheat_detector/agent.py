"""Cheat detector agent — multimodal webcam analysis + event aggregation.

Two responsibilities live in this module:

1. ``webcam_analyzer_agent`` — an ADK ``LlmAgent`` that wraps Gemini's
   multimodal endpoint and returns a structured ``WebcamFrameAnalysis``
   per frame captured from the candidate's webcam.
2. ``aggregate_cheat_flags`` — a *pure* deterministic helper that folds
   a heterogeneous stream of ``CheatEvent`` objects (browser-side
   trackers + per-frame webcam analyses) into a single
   ``CheatAnalysisReport`` ready for the coordinator's HITL gate.

The split is deliberate: heuristics like "5 tab switches => high" must
be testable, reviewable and modifiable without touching the LLM.
"""

from __future__ import annotations

import os
from collections import Counter
from datetime import datetime, timezone

from google.adk.agents.llm_agent import LlmAgent
from google.adk.runners import InMemoryRunner
from google.genai import types

from .prompts import WEBCAM_ANALYZER_SYSTEM_PROMPT
from .schemas import (
    CheatAnalysisReport,
    CheatEvent,
    CheatFlag,
    Recommendation,
    Severity,
    WebcamFrameAnalysis,
)

_MODEL: str = os.getenv("GEMINI_MODEL_DEV", "gemini-2.5-flash")
_APP_NAME: str = "aanya_cheat_detector"


webcam_analyzer_agent: LlmAgent = LlmAgent(
    name="webcam_analyzer",
    model=_MODEL,
    description=(
        "Multimodal Gemini analyser that inspects a single webcam frame for"
        " face visibility, additional people, and suspicious objects."
    ),
    instruction=WEBCAM_ANALYZER_SYSTEM_PROMPT,
    output_schema=WebcamFrameAnalysis,
    output_key="webcam_frame_analysis",
    # ``output_schema`` forces SingleFlow; pin transfer flags so the
    # agent never tries to delegate.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


# ---------------------------------------------------------------------------
# LLM helper
# ---------------------------------------------------------------------------


async def analyze_webcam_frame(
    frame_bytes: bytes,
    previous_frame_bytes: bytes | None = None,
) -> WebcamFrameAnalysis:
    """Invoke ``webcam_analyzer_agent`` against a single JPEG frame.

    Args:
        frame_bytes: Raw JPEG bytes of the most recent webcam capture.
        previous_frame_bytes: Optional JPEG bytes of the previous capture
            (typically 30 s earlier) used for identity-continuity checks.

    Returns:
        The parsed ``WebcamFrameAnalysis`` produced by Gemini.

    Raises:
        ValueError: If the agent returns no content the caller can
            parse. Network and credential errors surface as the
            underlying ``google.genai`` exceptions.
    """
    runner = InMemoryRunner(agent=webcam_analyzer_agent, app_name=_APP_NAME)
    session = await runner.session_service.create_session(
        app_name=_APP_NAME,
        user_id="cheat_detector",
    )

    parts: list[types.Part] = []
    if previous_frame_bytes is not None:
        parts.append(
            types.Part.from_bytes(data=previous_frame_bytes, mime_type="image/jpeg")
        )
        parts.append(types.Part(text="Previous frame (30 seconds earlier)."))
    parts.append(types.Part.from_bytes(data=frame_bytes, mime_type="image/jpeg"))
    parts.append(types.Part(text="Current frame. Analyse and respond."))

    message = types.Content(role="user", parts=parts)

    last_text: str = ""
    async for event in runner.run_async(
        user_id="cheat_detector",
        session_id=session.id,
        new_message=message,
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    last_text = part.text

    if not last_text:
        raise ValueError("webcam_analyzer_agent returned no parsable content")
    return WebcamFrameAnalysis.model_validate_json(last_text)


# ---------------------------------------------------------------------------
# Pure aggregation logic
# ---------------------------------------------------------------------------

# Severity escalation tables. Sorted thresholds are scanned in reverse so
# the highest matching count wins. ``None`` means the event type does not
# escalate based on count and uses ``_FIXED_SEVERITY`` instead.
_COUNT_THRESHOLDS: dict[str, list[tuple[int, Severity]]] = {
    "tab_switch": [(1, "low"), (3, "medium"), (5, "high")],
    "window_blur": [(1, "low"), (3, "medium"), (5, "high")],
    "fullscreen_exit": [(1, "low"), (2, "medium"), (3, "high")],
    "copy_detected": [(1, "low"), (3, "medium")],
    "right_click": [(1, "low"), (5, "medium")],
    "unusual_typing_burst": [(1, "low"), (2, "medium"), (3, "high")],
    "no_audio_detected": [(1, "low"), (3, "medium")],
}

# Event types that carry the same severity every time they fire.
_FIXED_SEVERITY: dict[str, Severity] = {
    "paste_detected": "high",
    "dev_tools_open": "high",
    "multiple_faces": "high",
}

_RISK_RANK: dict[Severity, int] = {"low": 0, "medium": 1, "high": 2}
_RANK_TO_RISK: dict[int, Severity] = {0: "low", 1: "medium", 2: "high"}

_RECOMMENDATION_FOR_RISK: dict[Severity, Recommendation] = {
    "low": "allow",
    "medium": "review_manually",
    "high": "disqualify",
}


def _grade_count(event_type: str, count: int) -> Severity | None:
    """Return the severity for the *n*th occurrence of ``event_type``.

    Returns ``None`` when ``event_type`` has no count-based table; the
    caller should fall back to ``_FIXED_SEVERITY``.
    """
    table = _COUNT_THRESHOLDS.get(event_type)
    if table is None:
        return None
    grade: Severity | None = None
    for threshold, severity in table:
        if count >= threshold:
            grade = severity
    return grade


def _grade_face_streak(streak: int) -> Severity:
    """Severity of *consecutive* ``face_not_visible`` frames."""
    if streak >= 3:
        return "high"
    if streak == 2:
        return "medium"
    return "low"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def aggregate_cheat_flags(
    events: list[CheatEvent],
    frame_analyses: list[WebcamFrameAnalysis] | None = None,
) -> CheatAnalysisReport:
    """Fold raw signals into a graded ``CheatAnalysisReport``.

    The function is intentionally side-effect free so it can be unit
    tested without ADK or network access. It applies these rules:

    * ``tab_switch`` / ``window_blur``: 1=low, 3=medium, 5=high.
    * ``fullscreen_exit``: 1=low, 2=medium, 3=high.
    * ``face_not_visible`` consecutive frames: 1=low, 2=medium, 3+=high.
    * ``multiple_faces`` (any frame): high, single immediate flag.
    * ``paste_detected`` (any event): high, single immediate flag.
    * ``dev_tools_open`` (any event): high, single immediate flag.
    * ``unusual_typing_burst``: 1=low, 2=medium, 3=high.

    The overall risk is the maximum severity across all flags. The
    recommendation is derived from the overall risk: low => allow,
    medium => review_manually, high => disqualify. An empty input
    returns ``low`` / ``allow``.

    Args:
        events: Raw cheat events from the browser-side trackers.
        frame_analyses: Optional ordered list of per-frame analyses
            produced by ``analyze_webcam_frame``. Used to add
            ``face_not_visible`` and ``multiple_faces`` flags that the
            backend synthesises from webcam analysis.

    Returns:
        A populated ``CheatAnalysisReport``.
    """
    events = list(events)
    frame_analyses = list(frame_analyses or [])

    round_id, candidate_id = _scope_from_events(events)
    flags: list[CheatFlag] = []

    # ---- Webcam-derived synthetic events ------------------------------
    consecutive_no_face = 0
    for analysis in frame_analyses:
        if analysis.face_count >= 2:
            flags.append(
                CheatFlag(
                    round_id=round_id,
                    candidate_id=candidate_id,
                    type="multiple_faces",
                    severity="high",
                    timestamp=_now(),
                    raw_data={
                        "face_count": analysis.face_count,
                        "confidence": analysis.confidence,
                    },
                )
            )
            consecutive_no_face = 0
            continue

        if not analysis.face_visible:
            consecutive_no_face += 1
            severity = _grade_face_streak(consecutive_no_face)
            flags.append(
                CheatFlag(
                    round_id=round_id,
                    candidate_id=candidate_id,
                    type="face_not_visible",
                    severity=severity,
                    timestamp=_now(),
                    raw_data={
                        "consecutive": consecutive_no_face,
                        "confidence": analysis.confidence,
                    },
                )
            )
        else:
            consecutive_no_face = 0

    # ---- Browser-side events ------------------------------------------
    counts: Counter[str] = Counter()
    last_event_for_type: dict[str, CheatEvent] = {}
    for event in events:
        counts[event.type] += 1
        last_event_for_type[event.type] = event

        # Always-high event types fire one flag per occurrence.
        if event.type in _FIXED_SEVERITY:
            flags.append(
                CheatFlag(
                    round_id=event.round_id,
                    candidate_id=event.candidate_id,
                    type=event.type,
                    severity=_FIXED_SEVERITY[event.type],
                    timestamp=event.timestamp,
                    raw_data=dict(event.details),
                )
            )

    # Count-based flags fire once per type, using the latest seen event
    # as the timestamp / raw_data carrier.
    for event_type, count in counts.items():
        severity = _grade_count(event_type, count)
        if severity is None:
            continue
        latest = last_event_for_type[event_type]
        flags.append(
            CheatFlag(
                round_id=latest.round_id,
                candidate_id=latest.candidate_id,
                type=event_type,
                severity=severity,
                timestamp=latest.timestamp,
                raw_data={"count": count, **latest.details},
            )
        )

    # ---- Roll-up ------------------------------------------------------
    overall_risk: Severity = "low"
    if flags:
        overall_risk = _RANK_TO_RISK[max(_RISK_RANK[f.severity] for f in flags)]
    recommendation = _RECOMMENDATION_FOR_RISK[overall_risk]
    summary = _build_summary(flags, overall_risk)

    return CheatAnalysisReport(
        round_id=round_id,
        candidate_id=candidate_id,
        total_events=len(events) + len(frame_analyses),
        flags=flags,
        overall_risk=overall_risk,
        summary=summary,
        recommendation=recommendation,
    )


def _scope_from_events(events: list[CheatEvent]) -> tuple[str, str]:
    """Extract ``(round_id, candidate_id)`` from the first event.

    Returns sentinel ``"unknown"`` strings when the list is empty so the
    report still validates.
    """
    if not events:
        return "unknown", "unknown"
    return events[0].round_id, events[0].candidate_id


def _build_summary(flags: list[CheatFlag], overall_risk: Severity) -> str:
    """Build a 1-2 sentence human-readable summary of the report."""
    if not flags:
        return "No suspicious activity detected during this round."
    by_type: Counter[str] = Counter(f.type for f in flags)
    parts = [f"{count}x {name.replace('_', ' ')}" for name, count in by_type.most_common()]
    return (
        f"Overall risk is {overall_risk}. Observed: " + ", ".join(parts) + "."
    )


__all__ = [
    "webcam_analyzer_agent",
    "analyze_webcam_frame",
    "aggregate_cheat_flags",
]
