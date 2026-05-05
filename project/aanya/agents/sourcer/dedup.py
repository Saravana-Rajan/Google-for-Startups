"""Deduplication for the Multi-Source Sourcer agent.

The same person may surface from more than one channel (e.g. their
LinkedIn profile and their GitHub account). We merge such records into
a single :class:`Candidate` so downstream agents see one row per human.

Strategy:

1. **Primary key**: lower-cased email address.
2. **Fallback key**: ``(normalised_name, last 10 digits of phone)``.
3. **Merge rule**: keep the record with more populated fields; copy
   any non-null field from the dropped record into the kept record's
   ``raw_data`` under ``raw_data['merged_from'][source]``.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from .models import Candidate

logger = logging.getLogger(__name__)


def _normalise_name(name: str) -> str:
    """Lower-case and collapse whitespace for fuzzy name matching."""
    return re.sub(r"\s+", " ", name.strip().lower())


def _normalise_phone(phone: Optional[str]) -> Optional[str]:
    """Reduce a phone number to its last 10 digits.

    This handles the difference between ``+91-9845012345`` and
    ``9845012345`` without doing full E.164 parsing.
    """
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 10:
        return None
    return digits[-10:]


def _key_for(candidate: Candidate) -> tuple[str, str]:
    """Compute a deterministic dedup key.

    Returns a ``(kind, value)`` tuple where ``kind`` is either
    ``"email"`` or ``"name_phone"``. Candidates with neither an email
    nor a phone get a synthetic ``"id"`` key based on their profile
    URL or name and will not collide with anyone.
    """
    if candidate.email:
        return ("email", candidate.email.lower())

    phone = _normalise_phone(candidate.phone)
    if phone:
        return ("name_phone", f"{_normalise_name(candidate.name)}|{phone}")

    if candidate.profile_url:
        return ("id", candidate.profile_url.lower())

    return ("id", f"name:{_normalise_name(candidate.name)}")


def _merge(primary: Candidate, secondary: Candidate) -> Candidate:
    """Merge ``secondary`` into ``primary`` non-destructively.

    The result keeps ``primary``'s identity (name + source) but pulls in
    any missing scalar fields from ``secondary`` and unions the skill
    lists. The full secondary payload is kept under
    ``raw_data['merged_from'][secondary.source]`` for traceability.
    """
    merged = primary.model_copy(deep=True)

    if not merged.email and secondary.email:
        merged.email = secondary.email
    if not merged.phone and secondary.phone:
        merged.phone = secondary.phone
    if not merged.profile_url and secondary.profile_url:
        merged.profile_url = secondary.profile_url
    if not merged.resume_url and secondary.resume_url:
        merged.resume_url = secondary.resume_url
    if not merged.headline and secondary.headline:
        merged.headline = secondary.headline
    if not merged.location and secondary.location:
        merged.location = secondary.location
    if merged.experience_years is None and secondary.experience_years is not None:
        merged.experience_years = secondary.experience_years

    if secondary.skills:
        seen = {s.lower() for s in merged.skills}
        for skill in secondary.skills:
            if skill.lower() not in seen:
                merged.skills.append(skill)
                seen.add(skill.lower())

    merged_from = merged.raw_data.setdefault("merged_from", {})
    merged_from[secondary.source] = secondary.raw_data or secondary.model_dump(
        exclude={"raw_data"}
    )

    return merged


def dedup_candidates(candidates: list[Candidate]) -> list[Candidate]:
    """Deduplicate candidates from across the four sourcing channels.

    Args:
        candidates: Flat list of candidates aggregated from every
            sub-sourcer.

    Returns:
        A new list containing one :class:`Candidate` per unique person.
        When duplicates are merged, the record with the most populated
        fields is kept as the primary and missing fields are filled in
        from the duplicate(s).
    """
    by_key: dict[tuple[str, str], Candidate] = {}

    for candidate in candidates:
        key = _key_for(candidate)
        existing = by_key.get(key)

        if existing is None:
            by_key[key] = candidate
            continue

        if candidate.filled_field_count() > existing.filled_field_count():
            primary, secondary = candidate, existing
        else:
            primary, secondary = existing, candidate

        by_key[key] = _merge(primary, secondary)
        logger.debug(
            "Merged duplicate candidate keyed by %s (%s + %s -> %s)",
            key,
            primary.source,
            secondary.source,
            by_key[key].source,
        )

    return list(by_key.values())
