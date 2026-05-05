"""Unit (and one skipped integration) tests for the Offer Generator agent.

Covers:
  * Pydantic schema validation for ``OfferContext``, ``OfferLetter``,
    and ``OfferProse``.
  * PDF generation produces a non-empty byte string starting with the
    standard ``%PDF-`` magic header.
  * GCS upload falls back to the local ``data/offers/`` directory when
    google-cloud-storage authentication is not available.
  * E-sign client returns a stub URL when ``DOCUSIGN_API_KEY`` is empty.
  * ``generate_offer`` runs end-to-end with the LLM, GCS, e-sign, and
    notifier all monkey-patched.
  * A skipped real-DocuSign integration test for manual runs.
"""

from __future__ import annotations

import asyncio
import os
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from agents.offer_generator import (
    OfferContext,
    OfferLetter,
    OfferProse,
    generate_offer,
    generate_offer_pdf,
    offer_drafter_agent,
    request_esign,
    upload_pdf_to_gcs,
)
from agents.offer_generator import agent as offer_agent_module


# ---------------------------------------------------------------------------
# Sample fixtures
# ---------------------------------------------------------------------------


def _base_context(**overrides) -> OfferContext:
    """Build a representative OfferContext, overriding selected fields."""
    payload = {
        "application_id": "app-001",
        "candidate_id": "cand-001",
        "candidate_name": "Aarav Sharma",
        "candidate_email": "aarav@example.com",
        "job_id": "job-123",
        "job_title": "Senior Backend Engineer (Python)",
        "company_name": "Acme Tech",
        "company_address": "Bengaluru, India",
        "base_salary_lpa": 32.0,
        "joining_bonus_lpa": 1.5,
        "equity_units": 1200,
        "joining_date": date(2026, 6, 2),
        "expiry_date": date(2026, 5, 19),
        "location": "Bengaluru (Hybrid)",
        "employment_type": "full_time",
        "notice_period_days": 60,
        "perks": ["Health insurance", "Stock options", "Remote-friendly"],
        "interview_highlights": [
            "Elegant solution to the rate-limiter problem in the coding round",
            "Strong system-design reasoning in tech round 2",
        ],
    }
    payload.update(overrides)
    return OfferContext(**payload)


def _base_prose() -> OfferProse:
    """Build a representative OfferProse for renderer tests."""
    return OfferProse(
        title="Offer of Employment",
        opening=(
            "Dear Aarav, we are delighted to extend an offer for the Senior "
            "Backend Engineer (Python) role at Acme Tech. Your elegant "
            "solution to the rate-limiter problem in the coding round really "
            "stood out. Your annual base will be Rs. 32.00 LPA (approximately "
            "Rs. 2,66,000 per month)."
        ),
        closing=(
            "Please review the attached letter and complete the e-signature "
            "by 19 May 2026. Looking forward to having you on the team."
        ),
        signature_block="Warm regards,\nTalent Acquisition, Acme Tech",
    )


def _base_letter(context: OfferContext, prose: OfferProse) -> OfferLetter:
    """Build a representative OfferLetter for renderer tests."""
    return OfferLetter(
        id="offer-test-001",
        application_id=context.application_id,
        candidate_id=context.candidate_id,
        job_id=context.job_id,
        base_salary_lpa=context.base_salary_lpa,
        joining_bonus_lpa=context.joining_bonus_lpa,
        equity_units=context.equity_units,
        joining_date=context.joining_date,
        expiry_date=context.expiry_date,
        pdf_url="pending://",
        esign_url=None,
        personalized_prose="\n\n".join(
            [prose.opening, prose.closing, prose.signature_block]
        ),
        status="draft",
        sent_at=None,
        accepted_at=None,
        created_at=datetime.now(timezone.utc),
    )


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------


def test_offer_context_accepts_well_formed_payload() -> None:
    ctx = _base_context()
    assert ctx.candidate_email == "aarav@example.com"
    assert ctx.base_salary_lpa == 32.0
    assert ctx.employment_type == "full_time"
    assert "Health insurance" in ctx.perks


def test_offer_context_rejects_invalid_email() -> None:
    with pytest.raises(ValidationError):
        _base_context(candidate_email="not-an-email")


def test_offer_context_rejects_zero_or_negative_salary() -> None:
    with pytest.raises(ValidationError):
        _base_context(base_salary_lpa=0)
    with pytest.raises(ValidationError):
        _base_context(base_salary_lpa=-5)


def test_offer_context_rejects_invalid_employment_type() -> None:
    with pytest.raises(ValidationError):
        _base_context(employment_type="freelance")


def test_offer_letter_round_trips() -> None:
    ctx = _base_context()
    prose = _base_prose()
    letter = _base_letter(ctx, prose)
    payload = letter.model_dump_json()
    parsed = OfferLetter.model_validate_json(payload)
    assert parsed == letter


def test_offer_prose_requires_all_slots() -> None:
    with pytest.raises(ValidationError):
        OfferProse(title="Hi", opening="x", closing="y")  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# PDF generation
# ---------------------------------------------------------------------------


def test_generate_offer_pdf_returns_valid_pdf_bytes() -> None:
    ctx = _base_context()
    letter = _base_letter(ctx, _base_prose())

    pdf_bytes = generate_offer_pdf(letter, ctx)

    assert isinstance(pdf_bytes, bytes)
    # Every PDF starts with the magic header %PDF-.
    assert pdf_bytes.startswith(b"%PDF-")
    # Sanity check on size: a one-pager with text and tables should be
    # comfortably more than 1 KB.
    assert len(pdf_bytes) > 1024
    # PDFs end with %%EOF (sometimes followed by a newline).
    assert b"%%EOF" in pdf_bytes[-32:]


def test_generate_offer_pdf_with_no_perks_does_not_crash() -> None:
    ctx = _base_context(perks=[])
    letter = _base_letter(ctx, _base_prose())
    pdf_bytes = generate_offer_pdf(letter, ctx)
    assert pdf_bytes.startswith(b"%PDF-")


# ---------------------------------------------------------------------------
# Storage client (local fallback)
# ---------------------------------------------------------------------------


def test_upload_pdf_to_gcs_falls_back_to_local(tmp_path, monkeypatch) -> None:
    """When GCS is unavailable, the uploader writes to the local data dir."""
    monkeypatch.setenv("AANYA_DATA_DIR", str(tmp_path))

    # Force the GCS path to fail by stubbing the sync uploader to raise.
    from agents.offer_generator import storage_client as sc

    def _boom(_pdf, _bucket, _path) -> str:
        raise RuntimeError("no GCS credentials in test")

    monkeypatch.setattr(sc, "_upload_to_gcs_sync", _boom)

    pdf_bytes = b"%PDF-1.4\nfake\n%%EOF\n"
    object_path = "offers/cand-test/offer-xyz.pdf"

    url = asyncio.run(upload_pdf_to_gcs(pdf_bytes, object_path))

    assert url.startswith("file://")
    written_path = Path(url[len("file://") :])
    assert written_path.is_file()
    assert written_path.read_bytes() == pdf_bytes
    # The GCS-style "offers/" prefix must be stripped to avoid a doubled
    # data/offers/offers/... directory layout.
    assert "offers/offers" not in url


# ---------------------------------------------------------------------------
# E-sign client (stub mode)
# ---------------------------------------------------------------------------


def test_request_esign_stub_mode_returns_synthetic_url(monkeypatch) -> None:
    monkeypatch.delenv("DOCUSIGN_API_KEY", raising=False)
    url = asyncio.run(
        request_esign(
            pdf_bytes=b"%PDF-1.4 fake",
            signer_email="aarav@example.com",
            signer_name="Aarav Sharma",
        )
    )
    assert url.startswith("https://esign.hirejays.local/stub/")
    # The stub URL should embed a uuid4-like suffix.
    assert len(url.split("/")[-1]) >= 32


def test_request_esign_real_mode_raises_until_implemented(monkeypatch) -> None:
    monkeypatch.setenv("DOCUSIGN_API_KEY", "would-be-real")
    with pytest.raises(RuntimeError):
        asyncio.run(
            request_esign(
                pdf_bytes=b"%PDF-1.4 fake",
                signer_email="aarav@example.com",
                signer_name="Aarav Sharma",
            )
        )


# ---------------------------------------------------------------------------
# Agent-instantiation sanity
# ---------------------------------------------------------------------------


def test_offer_drafter_agent_is_configured() -> None:
    assert offer_drafter_agent.name == "offer_drafter_agent"
    assert offer_drafter_agent.model == "gemini-2.5-flash"
    assert offer_drafter_agent.output_schema is OfferProse
    assert offer_drafter_agent.disallow_transfer_to_parent is True
    assert offer_drafter_agent.disallow_transfer_to_peers is True


# ---------------------------------------------------------------------------
# End-to-end generate_offer (mocked LLM, GCS, esign, notifier)
# ---------------------------------------------------------------------------


def test_generate_offer_end_to_end(monkeypatch, tmp_path) -> None:
    """Run generate_offer with every external dependency stubbed."""
    monkeypatch.setenv("AANYA_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("DOCUSIGN_API_KEY", raising=False)

    captured: dict[str, object] = {}

    async def _fake_draft(_context: OfferContext) -> OfferProse:
        captured["draft_called"] = True
        return _base_prose()

    async def _fake_notify(_context: OfferContext, _letter: OfferLetter) -> None:
        captured["notify_called"] = True

    # Force GCS fallback by stubbing the sync uploader to raise.
    from agents.offer_generator import storage_client as sc

    def _boom(_pdf, _bucket, _path) -> str:
        raise RuntimeError("no GCS credentials in test")

    monkeypatch.setattr(sc, "_upload_to_gcs_sync", _boom)
    monkeypatch.setattr(offer_agent_module, "draft_offer_prose", _fake_draft)
    monkeypatch.setattr(offer_agent_module, "_notify_candidate", _fake_notify)

    ctx = _base_context()
    letter = asyncio.run(generate_offer(ctx, notify_candidate=True))

    assert captured.get("draft_called") is True
    assert captured.get("notify_called") is True

    assert isinstance(letter, OfferLetter)
    assert letter.candidate_id == ctx.candidate_id
    assert letter.application_id == ctx.application_id
    assert letter.base_salary_lpa == ctx.base_salary_lpa
    assert letter.pdf_url.startswith("file://")
    assert letter.esign_url is not None
    assert letter.esign_url.startswith("https://esign.hirejays.local/stub/")
    assert letter.status == "sent"
    assert letter.sent_at is not None

    # The prose must contain the personalised highlight from the prose
    # fixture (the rate-limiter line) and the standard closing.
    assert "rate-limiter" in letter.personalized_prose
    assert "Looking forward to having you on the team" in letter.personalized_prose

    # The PDF must actually exist on disk under the local fallback dir.
    written_path = Path(letter.pdf_url[len("file://") :])
    assert written_path.is_file()
    assert written_path.read_bytes().startswith(b"%PDF-")


def test_generate_offer_skips_notifier_when_disabled(monkeypatch, tmp_path) -> None:
    """notify_candidate=False must not call the auto-notifier."""
    monkeypatch.setenv("AANYA_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("DOCUSIGN_API_KEY", raising=False)

    async def _fake_draft(_context: OfferContext) -> OfferProse:
        return _base_prose()

    notify_calls: list[int] = []

    async def _fake_notify(_context: OfferContext, _letter: OfferLetter) -> None:
        notify_calls.append(1)

    from agents.offer_generator import storage_client as sc

    def _boom(_pdf, _bucket, _path) -> str:
        raise RuntimeError("no GCS credentials in test")

    monkeypatch.setattr(sc, "_upload_to_gcs_sync", _boom)
    monkeypatch.setattr(offer_agent_module, "draft_offer_prose", _fake_draft)
    monkeypatch.setattr(offer_agent_module, "_notify_candidate", _fake_notify)

    ctx = _base_context()
    letter = asyncio.run(generate_offer(ctx, notify_candidate=False))

    assert notify_calls == []
    assert isinstance(letter, OfferLetter)


# ---------------------------------------------------------------------------
# Skipped real-DocuSign integration test (manual runs only)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not os.getenv("DOCUSIGN_API_KEY"),
    reason="needs a real DOCUSIGN_API_KEY env var",
)
@pytest.mark.skip(reason="real DocuSign send disabled by default; remove this skip to run")
def test_real_docusign_send() -> None:
    """End-to-end real DocuSign envelope creation. Manual only.

    Run with::

        DOCUSIGN_API_KEY=... DOCUSIGN_ACCOUNT_ID=... \\
        DOCUSIGN_USER_ID=... DOCUSIGN_PRIVATE_KEY=... \\
        DOCUSIGN_BASE_URL=https://demo.docusign.net/restapi \\
        DOCUSIGN_RETURN_URL=https://hirejays.local/offer/return \\
        AANYA_TEST_RECIPIENT=you@example.com \\
        pytest tests/test_offer_generator.py::test_real_docusign_send \\
            -k "not skip"
    """
    recipient = os.getenv("AANYA_TEST_RECIPIENT", "test@example.com")
    ctx = _base_context(candidate_email=recipient)
    letter = asyncio.run(generate_offer(ctx, notify_candidate=False))
    assert letter.esign_url is not None
    assert "docusign" in letter.esign_url.lower()
