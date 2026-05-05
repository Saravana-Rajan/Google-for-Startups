"""cheat_detector agent — flags suspicious patterns during online tests.

Public API:

* :class:`CheatEvent`, :class:`WebcamFrameAnalysis`, :class:`CheatFlag`,
  :class:`CheatAnalysisReport` — Pydantic schemas shared with the
  frontend trackers and the FastAPI bridge.
* :data:`webcam_analyzer_agent` — ADK ``LlmAgent`` for multimodal
  per-frame analysis.
* :func:`analyze_webcam_frame` — async helper that runs the agent on a
  single JPEG frame.
* :func:`aggregate_cheat_flags` — pure heuristic that grades a stream of
  events into a final :class:`CheatAnalysisReport`.
"""

from .agent import (
    aggregate_cheat_flags,
    analyze_webcam_frame,
    webcam_analyzer_agent,
)
from .prompts import WEBCAM_ANALYZER_SYSTEM_PROMPT
from .schemas import (
    CheatAnalysisReport,
    CheatEvent,
    CheatEventType,
    CheatFlag,
    Recommendation,
    Severity,
    WebcamFrameAnalysis,
)

__all__ = [
    "WEBCAM_ANALYZER_SYSTEM_PROMPT",
    "CheatAnalysisReport",
    "CheatEvent",
    "CheatEventType",
    "CheatFlag",
    "Recommendation",
    "Severity",
    "WebcamFrameAnalysis",
    "aggregate_cheat_flags",
    "analyze_webcam_frame",
    "webcam_analyzer_agent",
]
