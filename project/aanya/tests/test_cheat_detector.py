"""Unit tests for the cheat_detector agent.

Tests fall into three groups:

1. Schema validation — every Pydantic contract roundtrips.
2. Aggregation logic — deterministic severity rules.
3. Agent wiring + a mocked webcam analysis call. The Gemini integration
   test is skipped by default so CI never hits the live API.
"""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from google.adk.agents.llm_agent import LlmAgent

from aanya.agents.cheat_detector import (
    CheatAnalysisReport,
    CheatEvent,
    CheatFlag,
    WebcamFrameAnalysis,
    aggregate_cheat_flags,
    analyze_webcam_frame,
    webcam_analyzer_agent,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _ts(seconds: int = 0) -> datetime:
    """Deterministic timestamp helper — UTC, second precision."""
    return datetime(2026, 5, 5, 10, 0, seconds, tzinfo=timezone.utc)


def _event(event_type: str, *, second: int = 0, **details: object) -> CheatEvent:
    return CheatEvent(
        type=event_type,  # type: ignore[arg-type]
        timestamp=_ts(second),
        round_id="round_1",
        candidate_id="cand_42",
        details=details,
    )


# ---------------------------------------------------------------------------
# Agent wiring
# ---------------------------------------------------------------------------


def test_webcam_analyzer_is_llm_agent() -> None:
    """The webcam analyser must be an ADK ``LlmAgent`` instance."""
    assert isinstance(webcam_analyzer_agent, LlmAgent)


def test_webcam_analyzer_name_and_model() -> None:
    """Stable name + non-empty model string (env-overridable)."""
    assert webcam_analyzer_agent.name == "webcam_analyzer"
    assert isinstance(webcam_analyzer_agent.model, str)
    assert webcam_analyzer_agent.model


def test_webcam_analyzer_uses_structured_output() -> None:
    """``output_schema`` must be ``WebcamFrameAnalysis`` so JSON parses."""
    assert webcam_analyzer_agent.output_schema is WebcamFrameAnalysis
    assert webcam_analyzer_agent.output_key == "webcam_frame_analysis"
    # ``output_schema`` requires both transfer flags to be off so the
    # agent runs in SingleFlow.
    assert webcam_analyzer_agent.disallow_transfer_to_parent is True
    assert webcam_analyzer_agent.disallow_transfer_to_peers is True


# ---------------------------------------------------------------------------
# Schema roundtrips
# ---------------------------------------------------------------------------


def test_cheat_event_roundtrip() -> None:
    """Hand-built ``CheatEvent`` validates and re-serialises."""
    event = CheatEvent(
        type="tab_switch",
        timestamp=_ts(),
        round_id="r",
        candidate_id="c",
        details={"hidden_ms": 1234},
    )
    payload = event.model_dump_json()
    again = CheatEvent.model_validate_json(payload)
    assert again.type == "tab_switch"
    assert again.details["hidden_ms"] == 1234


def test_webcam_frame_analysis_validates_confidence_bounds() -> None:
    """``confidence`` is clamped to [0, 1] by the schema."""
    ok = WebcamFrameAnalysis(face_visible=True, face_count=1, confidence=0.7)
    assert ok.confidence == 0.7
    with pytest.raises(ValueError):
        WebcamFrameAnalysis(face_visible=True, face_count=1, confidence=1.4)


def test_cheat_flag_optional_evidence_url() -> None:
    """``evidence_url`` is optional and defaults to ``None``."""
    flag = CheatFlag(
        round_id="r",
        candidate_id="c",
        type="tab_switch",
        severity="medium",
        timestamp=_ts(),
    )
    assert flag.evidence_url is None
    assert flag.raw_data == {}


# ---------------------------------------------------------------------------
# Aggregation rules
# ---------------------------------------------------------------------------


def test_aggregate_no_events_is_low_risk() -> None:
    report = aggregate_cheat_flags([], [])
    assert isinstance(report, CheatAnalysisReport)
    assert report.flags == []
    assert report.overall_risk == "low"
    assert report.recommendation == "allow"
    assert report.total_events == 0
    assert "No suspicious" in report.summary


def test_single_tab_switch_is_low() -> None:
    report = aggregate_cheat_flags([_event("tab_switch")])
    assert len(report.flags) == 1
    assert report.flags[0].severity == "low"
    assert report.overall_risk == "low"
    assert report.recommendation == "allow"


def test_three_tab_switches_is_medium() -> None:
    events = [_event("tab_switch", second=i) for i in range(3)]
    report = aggregate_cheat_flags(events)
    tab_flags = [f for f in report.flags if f.type == "tab_switch"]
    assert len(tab_flags) == 1
    assert tab_flags[0].severity == "medium"
    assert tab_flags[0].raw_data["count"] == 3
    assert report.overall_risk == "medium"
    assert report.recommendation == "review_manually"


def test_five_tab_switches_is_high() -> None:
    events = [_event("tab_switch", second=i) for i in range(5)]
    report = aggregate_cheat_flags(events)
    tab_flags = [f for f in report.flags if f.type == "tab_switch"]
    assert tab_flags[0].severity == "high"
    assert report.overall_risk == "high"
    assert report.recommendation == "disqualify"


def test_paste_detected_is_immediately_high() -> None:
    report = aggregate_cheat_flags([_event("paste_detected")])
    assert report.flags[0].severity == "high"
    assert report.overall_risk == "high"
    assert report.recommendation == "disqualify"


def test_dev_tools_open_is_immediately_high() -> None:
    report = aggregate_cheat_flags([_event("dev_tools_open")])
    assert report.flags[0].severity == "high"
    assert report.recommendation == "disqualify"


def test_face_not_visible_streak_grades_medium_then_high() -> None:
    frames = [
        WebcamFrameAnalysis(face_visible=False, face_count=0, confidence=0.8),
        WebcamFrameAnalysis(face_visible=False, face_count=0, confidence=0.8),
        WebcamFrameAnalysis(face_visible=False, face_count=0, confidence=0.8),
    ]
    report = aggregate_cheat_flags([], frames)
    severities = [f.severity for f in report.flags if f.type == "face_not_visible"]
    assert severities == ["low", "medium", "high"]
    assert report.overall_risk == "high"


def test_face_visible_resets_streak() -> None:
    frames = [
        WebcamFrameAnalysis(face_visible=False, face_count=0, confidence=0.8),
        WebcamFrameAnalysis(face_visible=True, face_count=1, confidence=0.9),
        WebcamFrameAnalysis(face_visible=False, face_count=0, confidence=0.8),
    ]
    report = aggregate_cheat_flags([], frames)
    severities = [f.severity for f in report.flags if f.type == "face_not_visible"]
    # Two non-consecutive misses should stay 'low' each time.
    assert severities == ["low", "low"]
    assert report.overall_risk == "low"


def test_multiple_faces_is_immediately_high() -> None:
    frames = [WebcamFrameAnalysis(face_visible=True, face_count=2, confidence=0.9)]
    report = aggregate_cheat_flags([_event("tab_switch")], frames)
    types_ = {f.type for f in report.flags}
    assert "multiple_faces" in types_
    assert report.overall_risk == "high"
    assert report.recommendation == "disqualify"


def test_summary_mentions_all_flag_types() -> None:
    events = [
        _event("tab_switch", second=0),
        _event("tab_switch", second=1),
        _event("paste_detected", second=2),
    ]
    report = aggregate_cheat_flags(events)
    assert "tab switch" in report.summary
    assert "paste detected" in report.summary
    assert report.overall_risk == "high"


def test_total_events_counts_browser_and_frames() -> None:
    events = [_event("tab_switch", second=i) for i in range(2)]
    frames = [WebcamFrameAnalysis(face_visible=True, face_count=1, confidence=0.9)]
    report = aggregate_cheat_flags(events, frames)
    assert report.total_events == 3


# ---------------------------------------------------------------------------
# Mocked LLM call — verifies wiring without hitting Gemini.
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_analyze_webcam_frame_uses_runner() -> None:
    """``analyze_webcam_frame`` must construct a runner and parse JSON.

    We patch ``InMemoryRunner`` so no network call leaves the process.
    The fake runner yields a single event whose text payload is a valid
    ``WebcamFrameAnalysis`` JSON document.
    """
    expected = WebcamFrameAnalysis(
        face_visible=True,
        face_count=1,
        likely_same_person=True,
        suspicious_objects=[],
        confidence=0.92,
    )
    payload = expected.model_dump_json()

    class _FakePart:
        def __init__(self, text: str) -> None:
            self.text = text

    class _FakeContent:
        def __init__(self, text: str) -> None:
            self.parts = [_FakePart(text)]

    class _FakeEvent:
        def __init__(self, text: str) -> None:
            self.content = _FakeContent(text)

    class _FakeSession:
        id = "sess_1"

    class _FakeSessionService:
        async def create_session(self, **_kwargs: object) -> _FakeSession:
            return _FakeSession()

    class _FakeRunner:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            self.session_service = _FakeSessionService()

        async def run_async(self, **_kwargs: object):  # type: ignore[no-untyped-def]
            yield _FakeEvent(payload)

    with patch("aanya.agents.cheat_detector.agent.InMemoryRunner", _FakeRunner):
        result = await analyze_webcam_frame(b"fake-jpeg", previous_frame_bytes=b"prev")

    assert result == expected


@pytest.mark.asyncio
async def test_analyze_webcam_frame_raises_on_empty() -> None:
    """When the runner produces no text, the helper raises ``ValueError``."""

    class _FakeSession:
        id = "sess_1"

    class _FakeSessionService:
        async def create_session(self, **_kwargs: object) -> _FakeSession:
            return _FakeSession()

    class _FakeRunner:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            self.session_service = _FakeSessionService()

        async def run_async(self, **_kwargs: object):  # type: ignore[no-untyped-def]
            if False:
                yield None  # pragma: no cover — keep generator type
            return

    with patch("aanya.agents.cheat_detector.agent.InMemoryRunner", _FakeRunner):
        with pytest.raises(ValueError):
            await analyze_webcam_frame(b"fake-jpeg")


@pytest.mark.skip(reason="needs Vertex AI credentials")
def test_webcam_analyzer_live_call_integration() -> None:
    """Integration smoke-test against real Gemini multimodal endpoint.

    Skipped by default. Enable locally once
    ``GOOGLE_GENAI_USE_VERTEXAI=true`` and Vertex AI credentials are
    configured. Provide a real JPEG file via ``WEBCAM_TEST_FRAME`` env
    var.
    """
    import asyncio
    import os
    from pathlib import Path

    frame_path = os.getenv("WEBCAM_TEST_FRAME")
    assert frame_path, "set WEBCAM_TEST_FRAME to a local .jpg path"
    frame_bytes = Path(frame_path).read_bytes()
    result = asyncio.run(analyze_webcam_frame(frame_bytes))
    assert isinstance(result, WebcamFrameAnalysis)
