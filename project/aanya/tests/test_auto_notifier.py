"""Unit (and one skipped integration) tests for the Auto-Notifier agent.

Covers:
  * Pydantic schema validation for ``NotificationContext`` /
    ``DraftedEmail`` / ``NotificationResult``.
  * Template selection rules in :func:`pick_template`.
  * That every Jinja2 template in the package renders without error
    against a representative context and produces well-formed HTML.
  * That :func:`notify` runs end-to-end in stub mode (no real send) and
    returns a fully composed email plus a ``STUB_MODE`` result.
  * A skipped real-send test guarded on ``SMTP_PASSWORD`` for manual runs.
"""

from __future__ import annotations

import asyncio
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from agents.auto_notifier import (
    DraftedEmail,
    NotificationContext,
    NotificationResult,
    email_drafter_agent,
    html_to_plain,
    notify,
    pick_template,
    render_email,
)
from agents.auto_notifier.agent import _TEMPLATES_DIR

# ---------------------------------------------------------------------------
# Sample contexts
# ---------------------------------------------------------------------------


def _base_context(**overrides) -> NotificationContext:
    """Build a representative NotificationContext, overriding selected fields."""
    payload = {
        "candidate_id": "cand-001",
        "candidate_name": "Aarav Sharma",
        "candidate_email": "aarav@example.com",
        "job_id": "job-123",
        "job_title": "Senior Backend Engineer (Python)",
        "company_name": "Acme Tech",
        "round_type": "mcq",
        "round_score": 87.5,
        "decision": "shortlisted",
        "next_round_url": "https://aanya.ai/coding/abc123",
        "next_round_datetime": datetime(2026, 5, 12, 11, 0, tzinfo=timezone.utc),
        "interviewer_name": "Priya Iyer",
        "extra_context": {
            "offer_lpa": "32",
            "joining_bonus_inr": "1,50,000",
            "location": "Bengaluru (Hybrid)",
            "joining_date": "2 June 2026",
        },
    }
    payload.update(overrides)
    return NotificationContext(**payload)


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------


def test_notification_context_accepts_well_formed_payload() -> None:
    ctx = _base_context()
    assert ctx.candidate_email == "aarav@example.com"
    assert ctx.company_name == "Acme Tech"
    assert ctx.round_type == "mcq"


def test_notification_context_rejects_invalid_email() -> None:
    with pytest.raises(ValidationError):
        _base_context(candidate_email="not-an-email")


def test_notification_context_rejects_invalid_decision() -> None:
    with pytest.raises(ValidationError):
        _base_context(decision="hire")


def test_notification_context_rejects_invalid_round_type() -> None:
    with pytest.raises(ValidationError):
        _base_context(round_type="onsite")


def test_drafted_email_round_trips() -> None:
    email = DraftedEmail(
        to="aarav@example.com",
        subject="Welcome",
        html_body="<p>Hi</p>",
        plain_body="Hi",
        decision="shortlisted",
    )
    payload = email.model_dump_json()
    parsed = DraftedEmail.model_validate_json(payload)
    assert parsed == email


def test_notification_result_defaults() -> None:
    result = NotificationResult(
        sent=True,
        provider_status="STUB_MODE",
        sent_at=datetime.now(timezone.utc),
    )
    assert result.sent is True
    assert result.provider_message_id is None
    assert result.error_message is None


# ---------------------------------------------------------------------------
# Template selection
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("decision", "round_type", "expected"),
    [
        ("shortlisted", "mcq", "shortlisted_round_1.html"),
        ("shortlisted", "coding", "shortlisted_round_2.html"),
        ("shortlisted", "tech1", "shortlisted_round_3.html"),
        ("shortlisted", "tech2", "shortlisted_round_4.html"),
        ("shortlisted", "hr", "shortlisted_round_5.html"),
        ("rejected", "mcq", "rejected_round_1.html"),
        ("rejected", "coding", "rejected_round_2.html"),
        ("rejected", "tech1", "rejected_round_3.html"),
        ("rejected", "tech2", "rejected_round_4.html"),
        ("rejected", "hr", "rejected_round_5.html"),
    ],
)
def test_pick_template_round_decisions(decision, round_type, expected) -> None:
    ctx = _base_context(decision=decision, round_type=round_type)
    assert pick_template(ctx) == expected


@pytest.mark.parametrize(
    ("decision", "expected"),
    [
        ("interview_scheduled", "interview_scheduled.html"),
        ("offer_released", "offer_released.html"),
        ("joining_confirmed", "welcome_day_1.html"),
    ],
)
def test_pick_template_non_round_decisions(decision, expected) -> None:
    ctx = _base_context(decision=decision, round_type=None)
    assert pick_template(ctx) == expected


def test_pick_template_requires_round_type_for_round_decisions() -> None:
    ctx = _base_context(decision="shortlisted", round_type=None)
    with pytest.raises(ValueError):
        pick_template(ctx)


def test_pick_template_unsupported_decision_raises() -> None:
    ctx = _base_context(decision=None)
    with pytest.raises(ValueError):
        pick_template(ctx)


# ---------------------------------------------------------------------------
# Template rendering: every template must render valid HTML
# ---------------------------------------------------------------------------


_RENDERABLE_TEMPLATES: list[tuple[str, str | None, str | None]] = [
    ("shortlisted_round_1.html", "shortlisted", "mcq"),
    ("shortlisted_round_2.html", "shortlisted", "coding"),
    ("shortlisted_round_3.html", "shortlisted", "tech1"),
    ("shortlisted_round_4.html", "shortlisted", "tech2"),
    ("shortlisted_round_5.html", "shortlisted", "hr"),
    ("rejected_round_1.html", "rejected", "mcq"),
    ("rejected_round_2.html", "rejected", "coding"),
    ("rejected_round_3.html", "rejected", "tech1"),
    ("rejected_round_4.html", "rejected", "tech2"),
    ("rejected_round_5.html", "rejected", "hr"),
    ("interview_scheduled.html", "interview_scheduled", "tech1"),
    ("offer_released.html", "offer_released", None),
    ("welcome_day_1.html", "joining_confirmed", None),
]


def test_all_expected_template_files_exist() -> None:
    """Every named template must live on disk under templates/."""
    for filename, _, _ in _RENDERABLE_TEMPLATES:
        path: Path = _TEMPLATES_DIR / filename
        assert path.is_file(), f"Missing template file: {path}"


_TAG_RE = re.compile(r"<([a-zA-Z][a-zA-Z0-9]*)\b")
_CLOSE_TAG_RE = re.compile(r"</([a-zA-Z][a-zA-Z0-9]*)\s*>")
_VOID_TAGS = {"br", "img", "meta", "link", "input", "hr"}


def _assert_html_well_formed(html: str) -> None:
    """Lightweight regex-based well-formedness check.

    For each non-void open tag we ensure the same tag is closed somewhere
    later in the document. This catches the common rendering bugs (e.g.
    missing ``</p>`` or stray ``{% endblock %}``) without bringing in
    BeautifulSoup as a test-time dependency.
    """
    open_counts: dict[str, int] = {}
    for tag in _TAG_RE.findall(html):
        if tag.lower() in _VOID_TAGS:
            continue
        open_counts[tag.lower()] = open_counts.get(tag.lower(), 0) + 1

    close_counts: dict[str, int] = {}
    for tag in _CLOSE_TAG_RE.findall(html):
        close_counts[tag.lower()] = close_counts.get(tag.lower(), 0) + 1

    for tag, opens in open_counts.items():
        closes = close_counts.get(tag, 0)
        assert opens == closes, (
            f"HTML not well-formed: <{tag}> opened {opens} times, "
            f"closed {closes} times."
        )

    # Jinja blocks must be fully resolved.
    assert "{%" not in html, "Unrendered Jinja2 statement in output."
    assert "{{" not in html, "Unrendered Jinja2 expression in output."


@pytest.mark.parametrize(("filename", "decision", "round_type"), _RENDERABLE_TEMPLATES)
def test_template_renders_and_html_is_well_formed(
    filename: str, decision: str, round_type: str | None
) -> None:
    """Each template renders without error and produces well-formed HTML."""
    ctx = _base_context(decision=decision, round_type=round_type)
    drafted = render_email(ctx)

    assert drafted.html_body, f"{filename} produced an empty HTML body."
    assert drafted.plain_body, f"{filename} produced an empty plain body."
    assert drafted.subject, f"{filename} produced an empty subject."
    assert drafted.to == ctx.candidate_email
    assert drafted.decision == ctx.decision

    _assert_html_well_formed(drafted.html_body)

    # Candidate name must appear in the body for personalisation.
    assert "Aarav" in drafted.html_body
    assert "Aarav" in drafted.plain_body
    # Company name should appear too.
    assert ctx.company_name in drafted.html_body


def test_html_to_plain_strips_tags_and_drops_scripts() -> None:
    html = """
    <html><head><style>.x{color:red}</style></head>
    <body><p>Hello <strong>World</strong></p>
    <script>alert('x')</script>
    <p>Line two</p></body></html>
    """
    text = html_to_plain(html)
    assert "Hello World" in text
    assert "Line two" in text
    assert "alert" not in text
    assert "color:red" not in text


# ---------------------------------------------------------------------------
# notify() in stub mode
# ---------------------------------------------------------------------------


def test_notify_stub_mode_composes_and_does_not_send(monkeypatch) -> None:
    """In stub mode the email is composed and the result is STUB_MODE."""
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    ctx = _base_context(decision="shortlisted", round_type="mcq")

    drafted, result = asyncio.run(notify(ctx, send=True, personalize=False))

    assert isinstance(drafted, DraftedEmail)
    assert isinstance(result, NotificationResult)
    assert result.sent is True
    assert result.provider_status == "STUB_MODE"
    assert result.provider_message_id is None
    assert result.error_message is None
    assert drafted.subject
    assert "Aarav" in drafted.html_body


def test_notify_with_send_false_skips_provider(monkeypatch) -> None:
    """``send=False`` returns a NOT_SENT result without touching the provider."""
    monkeypatch.setenv("SMTP_PASSWORD", "would-be-real")
    ctx = _base_context(decision="rejected", round_type="hr")

    drafted, result = asyncio.run(notify(ctx, send=False, personalize=False))

    assert result.sent is False
    assert result.provider_status == "NOT_SENT"
    assert "Aarav" in drafted.plain_body


def test_notify_offer_released_uses_extra_context(monkeypatch) -> None:
    """Offer-letter template should surface offer_lpa from extra_context."""
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    ctx = _base_context(decision="offer_released", round_type=None)

    drafted, _ = asyncio.run(notify(ctx, send=True, personalize=False))

    assert "32 LPA" in drafted.html_body
    assert "1,50,000" in drafted.html_body
    assert "Bengaluru" in drafted.html_body


# ---------------------------------------------------------------------------
# Agent-instantiation sanity
# ---------------------------------------------------------------------------


def test_email_drafter_agent_is_configured() -> None:
    assert email_drafter_agent.name == "email_drafter_agent"
    assert email_drafter_agent.model == "gemini-2.5-flash"
    assert email_drafter_agent.output_schema is DraftedEmail
    assert email_drafter_agent.disallow_transfer_to_parent is True
    assert email_drafter_agent.disallow_transfer_to_peers is True


# ---------------------------------------------------------------------------
# Skipped real-send integration test (manual runs only)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not os.getenv("SMTP_PASSWORD"),
    reason="needs a real SMTP_PASSWORD env var",
)
@pytest.mark.skip(reason="real send disabled by default; remove this skip to run")
def test_real_send_via_smtp() -> None:
    """End-to-end real send. Manual only.

    Run with::

        SMTP_PASSWORD=app-password-here \\
        SMTP_USER=you@gmail.com \\
        AANYA_TEST_RECIPIENT=you@example.com \\
        pytest tests/test_auto_notifier.py::test_real_send_via_smtp \\
            -k "not skip"
    """
    recipient = os.getenv("AANYA_TEST_RECIPIENT", "test@example.com")
    ctx = _base_context(candidate_email=recipient)
    _, result = asyncio.run(notify(ctx, send=True, personalize=False))
    assert result.sent is True
    assert result.provider_status.startswith("2")
