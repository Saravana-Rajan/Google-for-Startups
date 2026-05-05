"""GitHub sourcing channel.

In production this module calls the GitHub Search API
(``https://api.github.com/search/users?q=language:python+location:bangalore``)
and converts each user into a :class:`Candidate`. For the Week 1
milestone we read a fixture instead.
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

_AANYA_ROOT = Path(__file__).resolve().parents[3]
_FIXTURE_PATH = _AANYA_ROOT / "data" / "fixtures" / "sample_github.json"

_GITHUB_USERS_URL = "https://api.github.com/search/users"


def _build_query(jd: dict[str, Any]) -> str:
    """Translate a refined JD into a GitHub search query string."""
    language = (jd.get("primary_language") or "python").lower()
    location = (jd.get("location") or "bangalore").lower().split(",")[0].strip()
    return f"language:{language} location:{location}"


async def search_github(jd: dict[str, Any]) -> list[Candidate]:
    """Search GitHub for candidates matching ``jd``.

    Args:
        jd: Refined job description from the JD Refiner agent.

    Returns:
        A list of :class:`Candidate` records with ``source="github"``.

    Notes:
        Real implementation (Week 2):

        - Use ``GITHUB_TOKEN`` (Bearer auth) for higher rate limits.
        - Hit ``GET _GITHUB_USERS_URL?q=<_build_query(jd)>``.
        - For each ``login`` in the result, fetch
          ``GET https://api.github.com/users/{login}`` to enrich the
          name, email, location, public_repos, followers.
    """
    # The real implementation would need this token - we touch it so
    # the import is meaningful, even in the stub path.
    _ = os.environ.get("GITHUB_TOKEN")
    _ = _build_query(jd)
    _ = _GITHUB_USERS_URL

    logger.info("GitHub sourcer (stub): loading fixture %s", _FIXTURE_PATH)
    items = await asyncio.to_thread(_load_fixture)
    return [_to_candidate(item) for item in items]


def _load_fixture() -> list[dict[str, Any]]:
    """Load the bundled GitHub fixture from disk."""
    with _FIXTURE_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _to_candidate(item: dict[str, Any]) -> Candidate:
    """Map a raw GitHub user record onto a :class:`Candidate`."""
    return Candidate(
        name=item["name"],
        email=item.get("email"),
        source="github",
        profile_url=item.get("profile_url"),
        headline=item.get("headline"),
        location=item.get("location"),
        skills=item.get("skills", []),
        raw_data=item,
    )
