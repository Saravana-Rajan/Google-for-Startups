"""Thin async wrapper around the HeyGen Streaming Avatar v2 REST API.

Used by Tech Interviewer 1 (Arjun, Round 3), and intended to be reused
unchanged by Tech Interviewer 2 (Vikram, Round 4) and HR Negotiator
(Ananya, Round 5). It is therefore avatar-agnostic: every function takes
the ``avatar_id`` / ``voice_id`` / ``session_id`` explicitly and never
hard-codes Arjun's defaults.

HeyGen endpoints used (Streaming Avatar v2)
-------------------------------------------
  * POST ``https://api.heygen.com/v1/streaming.new``
        Create a new streaming session for an avatar+voice pair.
        Returns ``{"data": {"session_id": ..., "url": ..., "access_token": ...}}``.
  * POST ``https://api.heygen.com/v1/streaming.start``
        Start the WebRTC stream after the client has joined.
  * POST ``https://api.heygen.com/v1/streaming.task``
        Send a text-to-speech "task" — the avatar speaks ``text``.
        Body: ``{"session_id": ..., "text": ..., "task_type": "repeat"}``.
  * POST ``https://api.heygen.com/v1/streaming.stop``
        Close the streaming session.

Reference: https://docs.heygen.com/reference/streaming-avatar-api

Stub-mode behaviour
-------------------
When ``HEYGEN_API_KEY`` is missing or empty every function short-
circuits: no network call is made, an in-memory ``stub-arjun-XXXX``
session id is generated, and any intended speech is logged at INFO
level. This lets local dev and CI run end-to-end without provisioning a
HeyGen account.
"""

from __future__ import annotations

import logging
import os
import uuid
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_HEYGEN_BASE_URL = "https://api.heygen.com"
_DEFAULT_TIMEOUT_SECONDS = 30.0


def _api_key() -> str:
    """Return the configured ``HEYGEN_API_KEY`` (possibly empty).

    Returns:
        The trimmed value of the env var, or ``""`` when unset.
    """
    return os.getenv("HEYGEN_API_KEY", "").strip()


def is_stub_mode() -> bool:
    """Whether the client should bypass the network and stub responses.

    Returns:
        True iff ``HEYGEN_API_KEY`` is missing or empty.
    """
    return not _api_key()


def _new_stub_session_id(prefix: str) -> str:
    """Generate a deterministic-looking but unique stub session id.

    Args:
        prefix: Short tag used to identify the calling persona,
            e.g. ``"arjun"``. Embedded into the returned id so logs are
            readable.

    Returns:
        A string of the form ``"stub-{prefix}-XXXXXXXX"``.
    """
    return f"stub-{prefix}-{uuid.uuid4().hex[:8]}"


def _headers() -> dict[str, str]:
    """Build the HeyGen auth + content-type headers.

    Returns:
        A header dict suitable for an ``httpx`` request.
    """
    return {
        "X-Api-Key": _api_key(),
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


async def create_streaming_session(
    avatar_id: str,
    voice_id: str,
    *,
    persona_tag: str = "avatar",
    quality: str = "medium",
) -> dict[str, Any]:
    """Open a HeyGen Streaming Avatar v2 session.

    Args:
        avatar_id: HeyGen avatar id (e.g. Arjun's male tech-interviewer
            avatar). Must be one the calling account has access to.
        voice_id: HeyGen voice id paired with the avatar.
        persona_tag: Short identifier (``"arjun"``, ``"vikram"``,
            ``"ananya"``) used only to label stub session ids in logs.
        quality: Stream quality preset HeyGen accepts; ``"low"``,
            ``"medium"``, or ``"high"``. Defaults to ``"medium"``.

    Returns:
        A dict with at minimum ``{"session_id": str}``. In live mode it
        also includes the WebRTC ``url`` and ``access_token`` HeyGen
        returns under ``data``. In stub mode it returns
        ``{"session_id": "stub-{persona_tag}-XXXX", "stub": True}``.

    Raises:
        httpx.HTTPStatusError: If HeyGen returns a non-2xx response in
            live mode.
    """
    if is_stub_mode():
        session_id = _new_stub_session_id(persona_tag)
        logger.info(
            "[heygen:STUB_MODE] would create session avatar=%s voice=%s -> %s",
            avatar_id,
            voice_id,
            session_id,
        )
        return {"session_id": session_id, "stub": True}

    payload = {
        "quality": quality,
        "avatar_id": avatar_id,
        "voice": {"voice_id": voice_id},
        "version": "v2",
    }
    async with httpx.AsyncClient(
        base_url=_HEYGEN_BASE_URL,
        timeout=_DEFAULT_TIMEOUT_SECONDS,
    ) as client:
        response = await client.post(
            "/v1/streaming.new",
            json=payload,
            headers=_headers(),
        )
        response.raise_for_status()
        body = response.json()

    data = body.get("data", body)
    session_id = data.get("session_id")
    if not session_id:
        raise RuntimeError(
            f"HeyGen streaming.new returned no session_id: {body!r}"
        )

    # Best-effort start so the caller does not have to make two calls.
    try:
        await _start_streaming_session(session_id)
    except httpx.HTTPStatusError as exc:  # pragma: no cover - network path
        logger.warning(
            "HeyGen streaming.start failed for session=%s: %r",
            session_id,
            exc,
        )

    return {"session_id": session_id, **data}


async def _start_streaming_session(session_id: str) -> None:
    """Issue ``streaming.start`` for an already-created session.

    Args:
        session_id: Session id returned by :func:`create_streaming_session`.
    """
    async with httpx.AsyncClient(
        base_url=_HEYGEN_BASE_URL,
        timeout=_DEFAULT_TIMEOUT_SECONDS,
    ) as client:
        response = await client.post(
            "/v1/streaming.start",
            json={"session_id": session_id},
            headers=_headers(),
        )
        response.raise_for_status()


async def speak(session_id: str, text: str) -> dict[str, Any]:
    """Make the avatar speak ``text`` in the given streaming session.

    Args:
        session_id: Session id returned by :func:`create_streaming_session`.
            If it is a stub id (``"stub-..."``) this function logs the
            intended speech and returns a stub success payload.
        text: The exact words the avatar should say.

    Returns:
        A dict containing the HeyGen task id when live, or
        ``{"stub": True, "session_id": ..., "text": ...}`` in stub mode.

    Raises:
        httpx.HTTPStatusError: If HeyGen returns a non-2xx response in
            live mode.
    """
    if is_stub_mode() or session_id.startswith("stub-"):
        logger.info(
            "[heygen:STUB_MODE] session=%s would speak: %s",
            session_id,
            text,
        )
        return {"stub": True, "session_id": session_id, "text": text}

    payload = {
        "session_id": session_id,
        "text": text,
        "task_type": "repeat",
    }
    async with httpx.AsyncClient(
        base_url=_HEYGEN_BASE_URL,
        timeout=_DEFAULT_TIMEOUT_SECONDS,
    ) as client:
        response = await client.post(
            "/v1/streaming.task",
            json=payload,
            headers=_headers(),
        )
        response.raise_for_status()
        return response.json()


async def close_session(session_id: str) -> dict[str, Any]:
    """Close a streaming session cleanly.

    Args:
        session_id: Session id returned by :func:`create_streaming_session`.

    Returns:
        The HeyGen response body in live mode, or
        ``{"stub": True, "closed": True}`` in stub mode.
    """
    if is_stub_mode() or session_id.startswith("stub-"):
        logger.info("[heygen:STUB_MODE] closing session=%s", session_id)
        return {"stub": True, "closed": True, "session_id": session_id}

    async with httpx.AsyncClient(
        base_url=_HEYGEN_BASE_URL,
        timeout=_DEFAULT_TIMEOUT_SECONDS,
    ) as client:
        response = await client.post(
            "/v1/streaming.stop",
            json={"session_id": session_id},
            headers=_headers(),
        )
        response.raise_for_status()
        return response.json()
