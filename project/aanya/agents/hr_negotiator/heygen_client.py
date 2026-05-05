"""HeyGen Streaming Avatar adapter for the HR Negotiator (Ananya) agent.

Wraps the HeyGen Streaming Avatar API (https://docs.heygen.com/) into a
small async surface so :mod:`agents.hr_negotiator.agent` can spin up
Ananya's avatar, push speech turns to her, and tear the session down
without touching HTTP plumbing.

Stub mode
---------
When ``HEYGEN_API_KEY`` is absent, every call returns a deterministic
synthetic value. This keeps unit tests offline and lets the demo render
a believable Round-5 flow without burning HeyGen quota.

# TODO(W3-shared): consolidate this client with the identical copy in
# ``agents/tech_interviewer_1/heygen_client.py`` and
# ``agents/tech_interviewer_2/heygen_client.py``. Three avatar agents
# share the exact same HTTP surface; once the W3 stream lands, move
# this into a shared ``agents/_shared/heygen_client.py`` module.
"""

from __future__ import annotations

import logging
import os
import uuid
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

#: Environment variable that holds the HeyGen API key. Absent -> stub mode.
_API_KEY_ENV = "HEYGEN_API_KEY"

#: HeyGen Streaming Avatar API base.
_HEYGEN_BASE_URL = "https://api.heygen.com"

#: Per-request timeout in seconds.
_HTTP_TIMEOUT = 30.0

#: Stub-mode session id prefix so callers can spot synthetic ids.
_STUB_SESSION_PREFIX = "stub-ananya-"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def is_stub_mode() -> bool:
    """Return ``True`` when no HeyGen API key is configured.

    Returns:
        ``True`` if the client should fabricate responses, ``False`` if
        it should make live HeyGen calls.
    """

    return not os.getenv(_API_KEY_ENV)


async def create_session(
    avatar_id: str,
    voice_id: str,
    quality: str = "high",
) -> str:
    """Create a HeyGen Streaming Avatar session for Ananya.

    Args:
        avatar_id: HeyGen avatar identifier (e.g. ``"Anna_public_3_20240108"``).
        voice_id: HeyGen voice identifier.
        quality: Stream quality preset; HeyGen accepts ``"low"``,
            ``"medium"``, ``"high"``.

    Returns:
        The HeyGen session id (or a synthetic ``stub-ananya-XXXX`` id
        when running offline).
    """

    if is_stub_mode():
        return f"{_STUB_SESSION_PREFIX}{uuid.uuid4().hex[:12]}"

    api_key = os.environ[_API_KEY_ENV]
    url = f"{_HEYGEN_BASE_URL}/v1/streaming.new"
    headers = {
        "X-Api-Key": api_key,
        "Content-Type": "application/json",
    }
    payload: dict[str, Any] = {
        "avatar_id": avatar_id,
        "voice": {"voice_id": voice_id},
        "quality": quality,
    }

    async with httpx.AsyncClient(timeout=httpx.Timeout(_HTTP_TIMEOUT)) as client:
        response = await client.post(url, headers=headers, json=payload)

    if response.status_code >= 400:
        logger.warning(
            "HeyGen create_session failed (%s): %s",
            response.status_code,
            response.text[:300],
        )
        return f"{_STUB_SESSION_PREFIX}{uuid.uuid4().hex[:12]}"

    body = response.json()
    return str(body.get("data", {}).get("session_id", ""))


async def speak(session_id: str, text: str) -> bool:
    """Push a speech turn to an active HeyGen session.

    Args:
        session_id: HeyGen session id returned by :func:`create_session`.
        text: The line Ananya should speak aloud.

    Returns:
        ``True`` if the request succeeded (or stub mode is active),
        ``False`` on a non-2xx HeyGen response.
    """

    if is_stub_mode() or session_id.startswith(_STUB_SESSION_PREFIX):
        logger.debug("HeyGen stub speak: session=%s text=%s", session_id, text[:80])
        return True

    api_key = os.environ[_API_KEY_ENV]
    url = f"{_HEYGEN_BASE_URL}/v1/streaming.task"
    headers = {
        "X-Api-Key": api_key,
        "Content-Type": "application/json",
    }
    payload = {"session_id": session_id, "text": text}

    async with httpx.AsyncClient(timeout=httpx.Timeout(_HTTP_TIMEOUT)) as client:
        response = await client.post(url, headers=headers, json=payload)

    if response.status_code >= 400:
        logger.warning(
            "HeyGen speak failed (%s): %s",
            response.status_code,
            response.text[:300],
        )
        return False
    return True


async def close_session(session_id: str) -> bool:
    """Close an active HeyGen Streaming Avatar session.

    Args:
        session_id: HeyGen session id returned by :func:`create_session`.

    Returns:
        ``True`` if the session was closed cleanly (or stub mode is
        active), ``False`` on a non-2xx HeyGen response.
    """

    if is_stub_mode() or session_id.startswith(_STUB_SESSION_PREFIX):
        logger.debug("HeyGen stub close: session=%s", session_id)
        return True

    api_key = os.environ[_API_KEY_ENV]
    url = f"{_HEYGEN_BASE_URL}/v1/streaming.stop"
    headers = {
        "X-Api-Key": api_key,
        "Content-Type": "application/json",
    }
    payload = {"session_id": session_id}

    async with httpx.AsyncClient(timeout=httpx.Timeout(_HTTP_TIMEOUT)) as client:
        response = await client.post(url, headers=headers, json=payload)

    if response.status_code >= 400:
        logger.warning(
            "HeyGen close_session failed (%s): %s",
            response.status_code,
            response.text[:300],
        )
        return False
    return True


__all__: list[str] = [
    "is_stub_mode",
    "create_session",
    "speak",
    "close_session",
]
