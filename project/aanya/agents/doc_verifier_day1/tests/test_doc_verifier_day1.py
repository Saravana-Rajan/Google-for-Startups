"""Unit and (skipped) integration tests for the Document Verifier + Day-1 Briefer.

The unit tests never call live Gemini; the ``Runner`` is patched out and
fake structured responses are injected. A single skipped integration
test exists for end-to-end multimodal verification against the synthetic
Aadhar fixture under ``data/fixtures/documents/sample_aadhar.png``.
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from google.genai import types
from pydantic import ValidationError

from agents.doc_verifier_day1 import (
    AADHAR_VERIFIER_SYSTEM_PROMPT,
    BANK_PASSBOOK_VERIFIER_SYSTEM_PROMPT,
    DAY1_BRIEFER_SYSTEM_PROMPT,
    PAN_VERIFIER_SYSTEM_PROMPT,
    Day1Briefing,
    Day1BriefingContext,
    DocumentSubmission,
    DocumentVerification,
    DocumentVerificationResult,
    aadhar_verifier_agent,
    bank_passbook_verifier_agent,
    day1_briefer_agent,
    generate_day1_briefing,
    pan_verifier_agent,
    verify_all_required,
    verify_document,
)

FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent.parent.parent
    / "data"
    / "fixtures"
    / "documents"
)


# ---------------------------------------------------------------------------
# Schema-level tests
# ---------------------------------------------------------------------------


def test_document_submission_validates() -> None:
    """A well-formed submission validates."""
    sub = DocumentSubmission(
        candidate_id="cand-001",
        type="aadhar",
        file_bytes=b"\x89PNG\r\n\x1a\n",
        file_name="aadhar.png",
        mime_type="image/png",
    )
    assert sub.type == "aadhar"
    assert sub.file_bytes.startswith(b"\x89PNG")


def test_document_submission_rejects_unknown_type() -> None:
    """``type`` is a closed Literal."""
    with pytest.raises(ValidationError):
        DocumentSubmission(
            candidate_id="cand-001",
            type="passport",  # type: ignore[arg-type]
            file_bytes=b"x",
            file_name="x.png",
            mime_type="image/png",
        )


def test_document_verification_confidence_must_be_in_unit_interval() -> None:
    """Confidence is bounded to [0, 1]."""
    with pytest.raises(ValidationError):
        DocumentVerification(
            candidate_id="cand-001",
            type="aadhar",
            verified=True,
            confidence=1.5,
            extracted_fields={},
            verified_at=datetime.now(timezone.utc),
        )


def test_document_verification_accepts_well_formed_payload() -> None:
    """A populated DocumentVerification round-trips cleanly."""
    verification = DocumentVerification(
        candidate_id="cand-001",
        type="aadhar",
        verified=True,
        confidence=0.92,
        extracted_fields={
            "aadhar_number": "XXXX XXXX 1234",
            "name": "Priya Sharma",
            "dob": "12/05/1996",
            "gender": "Female",
            "address": "12 MG Road, Bengaluru, KA 560001",
        },
        warnings=["Slight glare on bottom right corner."],
        verified_at=datetime.now(timezone.utc),
    )
    assert verification.verified is True
    assert verification.extracted_fields["aadhar_number"].endswith("1234")


def test_day1_briefing_context_defaults() -> None:
    """Context defaults populate things_to_bring and dress_code."""
    ctx = Day1BriefingContext(
        candidate_id="cand-001",
        candidate_name="Priya Sharma",
        candidate_email="priya@example.com",
        role_title="Senior Backend Engineer",
        office_address="Acme Tech HQ, Outer Ring Road, Bengaluru 560103",
        buddy_name="Karthik R",
        buddy_email="karthik@acme.example",
        schedule_blocks=[
            {"time": "9:30 AM", "title": "Welcome + breakfast", "description": "Meet the team."},
        ],
        contact_for_help="+91-90000-00000",
        joining_date=date(2026, 5, 12),
    )
    assert ctx.dress_code == "Smart casual"
    assert "Government ID" in ctx.things_to_bring


# ---------------------------------------------------------------------------
# Agent-instantiation tests
# ---------------------------------------------------------------------------


def test_aadhar_verifier_agent_is_configured() -> None:
    """Aadhar agent is wired with the right prompt + schema + model."""
    assert aadhar_verifier_agent.name == "aadhar_verifier_agent"
    assert aadhar_verifier_agent.model == "gemini-2.5-flash"
    assert aadhar_verifier_agent.output_schema is DocumentVerification
    assert aadhar_verifier_agent.disallow_transfer_to_parent is True
    assert aadhar_verifier_agent.disallow_transfer_to_peers is True
    assert "Aadhar" in (aadhar_verifier_agent.instruction or "")


def test_pan_verifier_agent_is_configured() -> None:
    """PAN agent is wired with the right prompt + schema + model."""
    assert pan_verifier_agent.name == "pan_verifier_agent"
    assert pan_verifier_agent.output_schema is DocumentVerification
    assert "PAN" in (pan_verifier_agent.instruction or "")


def test_bank_passbook_verifier_agent_is_configured() -> None:
    """Bank passbook agent is wired with the right prompt + schema + model."""
    assert bank_passbook_verifier_agent.name == "bank_passbook_verifier_agent"
    assert bank_passbook_verifier_agent.output_schema is DocumentVerification
    assert "IFSC" in (bank_passbook_verifier_agent.instruction or "")


def test_day1_briefer_agent_is_configured() -> None:
    """Briefer agent is wired with the right prompt + schema + model."""
    assert day1_briefer_agent.name == "day1_briefer_agent"
    assert day1_briefer_agent.output_schema is Day1Briefing
    assert "Day-1" in (day1_briefer_agent.instruction or "")


def test_prompt_constants_are_distinct() -> None:
    """The four prompts must be distinct strings."""
    prompts = {
        AADHAR_VERIFIER_SYSTEM_PROMPT,
        PAN_VERIFIER_SYSTEM_PROMPT,
        BANK_PASSBOOK_VERIFIER_SYSTEM_PROMPT,
        DAY1_BRIEFER_SYSTEM_PROMPT,
    }
    assert len(prompts) == 4


def test_helpers_are_coroutine_functions() -> None:
    """All public helpers are async."""
    assert asyncio.iscoroutinefunction(verify_document)
    assert asyncio.iscoroutinefunction(verify_all_required)
    assert asyncio.iscoroutinefunction(generate_day1_briefing)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def test_build_verifier_message_attaches_inline_data() -> None:
    """The verifier user message attaches file bytes as inline_data."""
    from agents.doc_verifier_day1.agent import _build_verifier_message

    sub = DocumentSubmission(
        candidate_id="cand-001",
        type="aadhar",
        file_bytes=b"\x89PNG\r\n\x1a\nfake",
        file_name="aadhar.png",
        mime_type="image/png",
    )
    msg = _build_verifier_message(sub)
    assert msg.role == "user"
    assert len(msg.parts) == 2

    img_part, text_part = msg.parts
    assert isinstance(img_part, types.Part)
    assert img_part.inline_data is not None
    assert img_part.inline_data.mime_type == "image/png"
    assert img_part.inline_data.data == sub.file_bytes
    assert text_part.text is not None
    assert "candidate_id: cand-001" in text_part.text
    assert "declared_type: aadhar" in text_part.text


def test_build_briefer_message_serialises_context() -> None:
    """The briefer user message embeds the context as JSON."""
    from agents.doc_verifier_day1.agent import _build_briefer_message

    ctx = Day1BriefingContext(
        candidate_id="cand-001",
        candidate_name="Priya Sharma",
        candidate_email="priya@example.com",
        role_title="Senior Backend Engineer",
        office_address="Acme Tech HQ, Bengaluru",
        buddy_name="Karthik R",
        buddy_email="karthik@acme.example",
        schedule_blocks=[],
        contact_for_help="+91-90000-00000",
        joining_date=date(2026, 5, 12),
    )
    msg = _build_briefer_message(ctx)
    assert msg.role == "user"
    assert msg.parts[0].text is not None
    assert "Priya Sharma" in msg.parts[0].text
    assert "Senior Backend Engineer" in msg.parts[0].text


# ---------------------------------------------------------------------------
# verify_document - mocked routing + parsing
# ---------------------------------------------------------------------------


def _fake_runner_for(verification: DocumentVerification):
    """Build a (Runner cls, SessionService cls) patch target for a fake event."""
    final_event = MagicMock()
    final_event.is_final_response.return_value = True
    final_part = MagicMock()
    final_part.text = verification.model_dump_json()
    final_part.thought = False
    final_event.content = MagicMock(parts=[final_part])

    async def fake_run_async(**_kwargs):  # noqa: ANN003 - test stub
        yield final_event

    mock_session = MagicMock(id="sess-1")
    mock_session_service = MagicMock()
    mock_session_service.create_session = AsyncMock(return_value=mock_session)
    mock_runner = MagicMock()
    mock_runner.run_async = fake_run_async
    return mock_runner, mock_session_service


@pytest.mark.parametrize(
    "doc_type, expected_agent_name",
    [
        ("aadhar", "aadhar_verifier_agent"),
        ("pan", "pan_verifier_agent"),
        ("bank_passbook", "bank_passbook_verifier_agent"),
        ("cancelled_cheque", "bank_passbook_verifier_agent"),
    ],
)
def test_verify_document_routes_to_correct_agent(
    doc_type: str, expected_agent_name: str
) -> None:
    """Each KYC doc type routes to its registered verifier agent."""
    fake_verification = DocumentVerification(
        candidate_id="cand-001",
        type=doc_type,  # type: ignore[arg-type]
        verified=True,
        confidence=0.9,
        extracted_fields={"sample": "value"},
        verified_at=datetime.now(timezone.utc),
    )
    mock_runner, mock_session_service = _fake_runner_for(fake_verification)

    with patch(
        "agents.doc_verifier_day1.agent.Runner"
    ) as mock_runner_cls, patch(
        "agents.doc_verifier_day1.agent.InMemorySessionService"
    ) as mock_session_cls:
        mock_session_cls.return_value = mock_session_service
        mock_runner_cls.return_value = mock_runner

        sub = DocumentSubmission(
            candidate_id="cand-001",
            type=doc_type,  # type: ignore[arg-type]
            file_bytes=b"\x89PNG\r\n\x1a\n",
            file_name=f"{doc_type}.png",
            mime_type="image/png",
        )
        result = asyncio.run(verify_document(sub))

    assert isinstance(result, DocumentVerification)
    assert result.candidate_id == "cand-001"
    assert result.type == doc_type
    mock_runner_cls.assert_called_once()
    _, kwargs = mock_runner_cls.call_args
    assert kwargs["agent"].name == expected_agent_name


def test_verify_document_optional_type_skips_llm() -> None:
    """Optional doc types (photo / education_cert) bypass the LLM verifier."""
    sub = DocumentSubmission(
        candidate_id="cand-001",
        type="photo",
        file_bytes=b"\x89PNG\r\n\x1a\n",
        file_name="photo.png",
        mime_type="image/png",
    )
    with patch("agents.doc_verifier_day1.agent.Runner") as mock_runner_cls:
        result = asyncio.run(verify_document(sub))
    mock_runner_cls.assert_not_called()
    assert result.verified is True
    assert result.type == "photo"


# ---------------------------------------------------------------------------
# verify_all_required - aggregate semantics
# ---------------------------------------------------------------------------


def _verification(
    doc_type: str, *, verified: bool = True, confidence: float = 0.95
) -> DocumentVerification:
    """Build a fake DocumentVerification for a given doc type."""
    return DocumentVerification(
        candidate_id="cand-001",
        type=doc_type,  # type: ignore[arg-type]
        verified=verified,
        confidence=confidence,
        extracted_fields={"placeholder": "value"},
        warnings=[],
        rejection_reason=None if verified else "Tampering detected.",
        verified_at=datetime.now(timezone.utc),
    )


def _submission(doc_type: str) -> DocumentSubmission:
    """Build a tiny placeholder submission for a given doc type."""
    return DocumentSubmission(
        candidate_id="cand-001",
        type=doc_type,  # type: ignore[arg-type]
        file_bytes=b"\x89PNG\r\n\x1a\n",
        file_name=f"{doc_type}.png",
        mime_type="image/png",
    )


def test_verify_all_required_all_verified() -> None:
    """3 required docs, all verified -> overall_status='all_verified'."""
    submissions = [_submission(t) for t in ("aadhar", "pan", "bank_passbook")]

    async def fake_verify(sub: DocumentSubmission) -> DocumentVerification:
        return _verification(sub.type, verified=True)

    with patch(
        "agents.doc_verifier_day1.agent.verify_document", side_effect=fake_verify
    ):
        result = asyncio.run(verify_all_required(submissions))

    assert isinstance(result, DocumentVerificationResult)
    assert result.submissions_processed == 3
    assert result.all_required_present is True
    assert result.missing_required == []
    assert result.overall_status == "all_verified"


def test_verify_all_required_cancelled_cheque_satisfies_bank_slot() -> None:
    """A cancelled_cheque counts toward the bank-document requirement."""
    submissions = [_submission(t) for t in ("aadhar", "pan", "cancelled_cheque")]

    async def fake_verify(sub: DocumentSubmission) -> DocumentVerification:
        return _verification(sub.type, verified=True)

    with patch(
        "agents.doc_verifier_day1.agent.verify_document", side_effect=fake_verify
    ):
        result = asyncio.run(verify_all_required(submissions))

    assert result.all_required_present is True
    assert result.overall_status == "all_verified"


def test_verify_all_required_some_failed() -> None:
    """3 required docs present but one fails -> overall_status='some_failed'."""
    submissions = [_submission(t) for t in ("aadhar", "pan", "bank_passbook")]

    async def fake_verify(sub: DocumentSubmission) -> DocumentVerification:
        # PAN fails, the rest pass.
        return _verification(sub.type, verified=(sub.type != "pan"))

    with patch(
        "agents.doc_verifier_day1.agent.verify_document", side_effect=fake_verify
    ):
        result = asyncio.run(verify_all_required(submissions))

    assert result.all_required_present is True
    assert result.missing_required == []
    assert result.overall_status == "some_failed"


def test_verify_all_required_missing_docs() -> None:
    """Only Aadhar submitted -> missing PAN + bank doc."""
    submissions = [_submission("aadhar")]

    async def fake_verify(sub: DocumentSubmission) -> DocumentVerification:
        return _verification(sub.type, verified=True)

    with patch(
        "agents.doc_verifier_day1.agent.verify_document", side_effect=fake_verify
    ):
        result = asyncio.run(verify_all_required(submissions))

    assert result.all_required_present is False
    assert set(result.missing_required) == {"pan", "bank_passbook"}
    assert result.overall_status == "missing_docs"


def test_verify_all_required_rejects_empty() -> None:
    """Empty submissions list raises."""
    with pytest.raises(ValueError):
        asyncio.run(verify_all_required([]))


def test_verify_all_required_rejects_mixed_candidate_ids() -> None:
    """Submissions must all share one candidate_id."""
    s1 = _submission("aadhar")
    s2 = DocumentSubmission(
        candidate_id="cand-002",
        type="pan",
        file_bytes=b"\x89PNG\r\n\x1a\n",
        file_name="pan.png",
        mime_type="image/png",
    )
    with pytest.raises(ValueError):
        asyncio.run(verify_all_required([s1, s2]))


# ---------------------------------------------------------------------------
# generate_day1_briefing - mocked LLM + auto_notifier
# ---------------------------------------------------------------------------


def _briefing_context() -> Day1BriefingContext:
    return Day1BriefingContext(
        candidate_id="cand-001",
        candidate_name="Priya Sharma",
        candidate_email="priya@example.com",
        role_title="Senior Backend Engineer",
        office_address="Acme Tech HQ, Outer Ring Road, Bengaluru 560103",
        reporting_time="9:30 AM IST",
        buddy_name="Karthik R",
        buddy_email="karthik@acme.example",
        schedule_blocks=[
            {
                "time": "9:30 AM",
                "title": "Welcome + breakfast",
                "description": "Meet the People Ops team.",
            },
            {
                "time": "10:30 AM",
                "title": "IT setup",
                "description": "Laptop handover and SSO enrolment.",
            },
        ],
        parking_info="Visitor parking is on Level B2.",
        contact_for_help="+91-90000-00000",
        joining_date=date(2026, 5, 12),
    )


def test_generate_day1_briefing_composes_email_no_send() -> None:
    """The briefer composes an email; with send_email=False nothing dispatches."""
    context = _briefing_context()
    fake_briefing = Day1Briefing(
        candidate_id="cand-001",
        context=context,
        email_html="<h2>Welcome, Priya!</h2><p>...</p>",
        email_plain="Welcome, Priya!\n...",
        sent=False,
        sent_at=None,
    )
    mock_runner, mock_session_service = _fake_runner_for_briefing(fake_briefing)

    with patch(
        "agents.doc_verifier_day1.agent.Runner"
    ) as mock_runner_cls, patch(
        "agents.doc_verifier_day1.agent.InMemorySessionService"
    ) as mock_session_cls:
        mock_session_cls.return_value = mock_session_service
        mock_runner_cls.return_value = mock_runner

        result = asyncio.run(generate_day1_briefing(context, send_email=False))

    assert isinstance(result, Day1Briefing)
    assert result.candidate_id == "cand-001"
    assert result.context.candidate_name == "Priya Sharma"
    assert "Welcome" in result.email_html
    assert result.sent is False
    assert result.sent_at is None
    mock_runner_cls.assert_called_once()
    _, kwargs = mock_runner_cls.call_args
    assert kwargs["agent"] is day1_briefer_agent


def test_generate_day1_briefing_dispatches_via_auto_notifier() -> None:
    """With send_email=True the briefer composes AND calls auto_notifier.notify."""
    from agents.auto_notifier.schemas import NotificationResult

    context = _briefing_context()
    fake_briefing = Day1Briefing(
        candidate_id="cand-001",
        context=context,
        email_html="<h2>Welcome, Priya!</h2>",
        email_plain="Welcome, Priya!",
        sent=False,
        sent_at=None,
    )
    mock_runner, mock_session_service = _fake_runner_for_briefing(fake_briefing)

    sent_at = datetime.now(timezone.utc)
    fake_result = NotificationResult(
        sent=True,
        provider_message_id="msg-123",
        provider_status="202 Accepted",
        sent_at=sent_at,
        error_message=None,
    )

    fake_drafted = MagicMock()
    fake_notify = AsyncMock(return_value=(fake_drafted, fake_result))

    with patch(
        "agents.doc_verifier_day1.agent.Runner"
    ) as mock_runner_cls, patch(
        "agents.doc_verifier_day1.agent.InMemorySessionService"
    ) as mock_session_cls, patch("agents.auto_notifier.notify", fake_notify):
        mock_session_cls.return_value = mock_session_service
        mock_runner_cls.return_value = mock_runner

        result = asyncio.run(generate_day1_briefing(context, send_email=True))

    assert result.sent is True
    assert result.sent_at == sent_at
    fake_notify.assert_awaited_once()
    notif_ctx = fake_notify.await_args.args[0]
    assert notif_ctx.decision == "joining_confirmed"
    assert notif_ctx.candidate_email == "priya@example.com"


def _fake_runner_for_briefing(briefing: Day1Briefing):
    """Build a Runner+SessionService stub that returns a fake Day1Briefing."""
    final_event = MagicMock()
    final_event.is_final_response.return_value = True
    final_part = MagicMock()
    final_part.text = briefing.model_dump_json()
    final_part.thought = False
    final_event.content = MagicMock(parts=[final_part])

    async def fake_run_async(**_kwargs):  # noqa: ANN003 - test stub
        yield final_event

    mock_session = MagicMock(id="sess-2")
    mock_session_service = MagicMock()
    mock_session_service.create_session = AsyncMock(return_value=mock_session)
    mock_runner = MagicMock()
    mock_runner.run_async = fake_run_async
    return mock_runner, mock_session_service


# ---------------------------------------------------------------------------
# Integration test (skipped by default; needs Vertex AI credentials).
# ---------------------------------------------------------------------------


@pytest.mark.skip(reason="needs Vertex AI credentials")
def test_verify_real_aadhar_sample_image() -> None:
    """End-to-end multimodal smoke test against the synthetic Aadhar fixture.

    Run manually with::

        GOOGLE_GENAI_USE_VERTEXAI=true \\
        GOOGLE_CLOUD_PROJECT=gemini-enterprise-475109 \\
        GOOGLE_CLOUD_LOCATION=us-central1 \\
        pytest agents/doc_verifier_day1/tests/test_doc_verifier_day1.py \\
            ::test_verify_real_aadhar_sample_image -k "not skip"

    The synthetic fixture is a clearly-labelled "SAMPLE - NOT A REAL
    AADHAR" image, so the verifier is expected to return verified=False
    with a rejection_reason mentioning the sample watermark / fictional
    name. We assert only that we get a parseable result back, not a
    specific verdict.
    """
    sample_path = FIXTURES_DIR / "sample_aadhar.png"
    image_bytes = sample_path.read_bytes()
    sub = DocumentSubmission(
        candidate_id="cand-real-001",
        type="aadhar",
        file_bytes=image_bytes,
        file_name="sample_aadhar.png",
        mime_type="image/png",
    )
    result = asyncio.run(verify_document(sub))
    assert isinstance(result, DocumentVerification)
    assert result.candidate_id == "cand-real-001"
    assert result.type == "aadhar"
