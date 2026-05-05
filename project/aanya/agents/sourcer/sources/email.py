"""Email-application sourcing channel.

In production this module logs into the configured Gmail/IMAP inbox,
filters for messages whose subject matches ``Application for ...`` (or
that have a ``.pdf`` attachment from a non-employee sender) and turns
each one into a :class:`Candidate`. Until the Gmail credentials wiring
is finished we read a fixture file instead.
"""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

from ..models import Candidate

logger = logging.getLogger(__name__)

_AANYA_ROOT = Path(__file__).resolve().parents[3]
_FIXTURE_PATH = _AANYA_ROOT / "data" / "fixtures" / "sample_emails.json"


async def search_email_applications(jd: dict[str, Any]) -> list[Candidate]:
    """Scan the inbox for fresh job applications matching ``jd``.

    Args:
        jd: Refined job description from the JD Refiner agent. Used to
            build the Gmail search query in the real implementation.

    Returns:
        A list of :class:`Candidate` records with ``source="email"``.

    Notes:
        Real implementation (Week 2):

        - Authenticate with Gmail API using a service account / OAuth.
        - ``q`` filter: ``newer_than:7d AND (subject:"Application for"
          OR has:attachment filename:pdf)``.
        - For each message, parse the sender, attempt to extract a
          phone number from the body, and store the attachment in GCS.
    """
    # Live JD parameters that the real implementation would consume.
    _ = jd.get("title")
    _ = jd.get("posting_id")

    logger.info("Email sourcer (stub): loading fixture %s", _FIXTURE_PATH)
    items = await asyncio.to_thread(_load_fixture)
    return [_to_candidate(item) for item in items]


def _load_fixture() -> list[dict[str, Any]]:
    """Load the bundled email fixture from disk."""
    with _FIXTURE_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _to_candidate(item: dict[str, Any]) -> Candidate:
    """Map a parsed email record onto a :class:`Candidate`."""
    return Candidate(
        name=item.get("from_name") or "Unknown",
        email=item.get("from_email"),
        phone=item.get("phone"),
        source="email",
        resume_url=item.get("resume_url"),
        headline=item.get("headline") or item.get("subject"),
        location=item.get("location"),
        skills=item.get("skills", []),
        experience_years=item.get("experience_years"),
        raw_data=item,
    )
