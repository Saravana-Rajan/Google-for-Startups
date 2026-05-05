"""LinkedIn sourcing channel.

In production this module calls the Apify actor
``apify/linkedin-jobs-scraper`` (see
https://apify.com/apify/linkedin-jobs-scraper) and converts every result
into a :class:`Candidate`. For the Week 1 milestone the live call is
stubbed and we instead read a fixture file that emulates a typical
Apify response for a "Python developer Bangalore" search.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Any

from ..models import Candidate

logger = logging.getLogger(__name__)

# Project root: .../aanya/
_AANYA_ROOT = Path(__file__).resolve().parents[3]
_FIXTURE_PATH = _AANYA_ROOT / "data" / "fixtures" / "sample_linkedin_candidates.json"

# Apify actor reference, used by the (commented-out) real implementation.
_APIFY_ACTOR_ID = "apify/linkedin-jobs-scraper"
_APIFY_RUN_URL = f"https://api.apify.com/v2/acts/{_APIFY_ACTOR_ID.replace('/', '~')}/run-sync-get-dataset-items"


def _build_actor_input(jd: dict[str, Any]) -> dict[str, Any]:
    """Translate a refined JD into Apify actor input."""
    return {
        "queries": [jd.get("title", "Python Developer")],
        "locations": [jd.get("location", "Bengaluru, India")],
        "rows": jd.get("max_candidates", 25),
    }


async def search_linkedin(jd: dict[str, Any]) -> list[Candidate]:
    """Search LinkedIn for candidates matching ``jd``.

    Args:
        jd: Refined job description (output of the JD Refiner agent).
            Expected keys include ``title``, ``location``, ``skills``,
            and optionally ``max_candidates``.

    Returns:
        A list of :class:`Candidate` objects with ``source="linkedin"``.

    Notes:
        The real implementation (Week 2) will use the Apify actor
        ``apify/linkedin-jobs-scraper`` and the ``APIFY_API_KEY`` env
        var. Until then this returns fixture data.
    """
    # ------------------------------------------------------------------
    # Real implementation (Week 2). Kept here for reference.
    # ------------------------------------------------------------------
    # api_key = os.environ.get("APIFY_API_KEY")
    # if not api_key:
    #     raise RuntimeError("APIFY_API_KEY env var not set")
    # async with httpx.AsyncClient(timeout=120) as client:
    #     resp = await client.post(
    #         _APIFY_RUN_URL,
    #         params={"token": api_key},
    #         json=_build_actor_input(jd),
    #     )
    #     resp.raise_for_status()
    #     items = resp.json()
    # ------------------------------------------------------------------

    # We intentionally read the fixture - APIFY_API_KEY is touched only
    # so the linter is happy and so any dev who exports it sees no
    # change in behaviour.
    _ = os.environ.get("APIFY_API_KEY")
    _ = _build_actor_input(jd)

    logger.info("LinkedIn sourcer (stub): loading fixture %s", _FIXTURE_PATH)
    items = await asyncio.to_thread(_load_fixture)

    return [_to_candidate(item) for item in items]


def _load_fixture() -> list[dict[str, Any]]:
    """Read the bundled LinkedIn fixture from disk."""
    with _FIXTURE_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _to_candidate(item: dict[str, Any]) -> Candidate:
    """Map a raw LinkedIn record onto a :class:`Candidate`."""
    return Candidate(
        name=item["name"],
        email=item.get("email"),
        phone=item.get("phone"),
        source="linkedin",
        profile_url=item.get("profile_url"),
        headline=item.get("headline"),
        location=item.get("location"),
        skills=item.get("skills", []),
        experience_years=item.get("experience_years"),
        raw_data=item,
    )
