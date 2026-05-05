"""Naukri sourcing channel.

Naukri exposes job-application activity as RSS feeds (the live URL
looks like ``https://www.naukri.com/jobapi/.../rss?skill=python``).
For development we parse the bundled fixture
``data/fixtures/sample_naukri.xml`` instead of hitting the network.
"""

from __future__ import annotations

import asyncio
import logging
import re
from pathlib import Path
from typing import Any

import feedparser

from ..models import Candidate

logger = logging.getLogger(__name__)

_AANYA_ROOT = Path(__file__).resolve().parents[3]
_FIXTURE_PATH = _AANYA_ROOT / "data" / "fixtures" / "sample_naukri.xml"

# A naive but workable extractor for "(N yrs)" patterns inside RSS titles.
_YEARS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*yrs?", re.IGNORECASE)


def _build_feed_url(jd: dict[str, Any]) -> str:
    """Build the live Naukri RSS URL for a refined JD.

    Used by the production code path (Week 2). For the Week 1 stub we
    simply parse the local fixture instead.
    """
    skill = (jd.get("primary_skill") or "python").lower()
    location = (jd.get("location") or "bangalore").lower()
    return (
        "https://www.naukri.com/jobapi/v3/applications/feed/rss"
        f"?skill={skill}&location={location}"
    )


async def search_naukri(jd: dict[str, Any]) -> list[Candidate]:
    """Search Naukri's RSS feed for candidate applications.

    Args:
        jd: Refined job description from the JD Refiner agent.

    Returns:
        A list of :class:`Candidate` records with ``source="naukri"``.
    """
    _ = _build_feed_url(jd)  # keep the helper warm and lint-clean

    logger.info("Naukri sourcer (stub): parsing fixture %s", _FIXTURE_PATH)
    feed = await asyncio.to_thread(feedparser.parse, str(_FIXTURE_PATH))
    return [_entry_to_candidate(entry) for entry in feed.entries]


def _entry_to_candidate(entry: Any) -> Candidate:
    """Map a single ``feedparser`` entry to a :class:`Candidate`.

    Args:
        entry: A ``feedparser.FeedParserDict`` entry.

    Returns:
        The corresponding Candidate.
    """
    title = getattr(entry, "title", "") or ""
    # Title format: "Name - Headline (N yrs) - Location"
    name_part, _, rest = title.partition(" - ")
    name = name_part.strip() or "Unknown"

    headline = ""
    location = None
    if rest:
        # Drop trailing " - Location" if present
        if " - " in rest:
            headline_chunk, _, location = rest.rpartition(" - ")
            headline = headline_chunk.strip()
            location = location.strip() or None
        else:
            headline = rest.strip()

    years_match = _YEARS_RE.search(title)
    experience_years = float(years_match.group(1)) if years_match else None

    raw = {
        "title": title,
        "link": getattr(entry, "link", None),
        "description": getattr(entry, "description", None),
        "category": getattr(entry, "category", None),
        "pubDate": getattr(entry, "published", None),
        "guid": getattr(entry, "id", None),
    }

    return Candidate(
        name=name,
        email=getattr(entry, "author", None),
        source="naukri",
        profile_url=getattr(entry, "link", None),
        headline=headline or None,
        location=location,
        experience_years=experience_years,
        raw_data=raw,
    )
