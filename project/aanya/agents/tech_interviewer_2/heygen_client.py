"""Thin async client for HeyGen's Streaming Avatar API.

This is the transport Vikram (the Round 4 system-design AI interviewer)
uses to speak to the candidate over a HeyGen-hosted video session. The
client only does what the interview runtime actually needs:

* create a streaming session for a given avatar + voice,
* push text for the avatar to speak,
* close the session cleanly.

We deliberately keep this small because the canonical HeyGen client is
expected to live in :mod:`agents.tech_interviewer_1.heygen_client` once
that sibling agent ships. When it does, both Round 3 (Arjun) and Round 4
(Vikram) should import a shared module.

# TODO(W3-shared): consolidate this client with
# ``agents.tech_interviewer_1.heygen_client`` into a shared module
# (``agents.shared.heygen_client``) once W3-A's parallel build lands.
The two copies must stay byte-identical until then.

Reference: https://docs.heygen.com/reference/streaming-avatar-api
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx

# HeyGen v1 streaming endpoints. Centralised here so the consolidation
# refactor (see TODO above) only touches one place.
_HEYGEN_BASE_URL: str = os.getenv("HEYGEN_BASE_URL", "https://api.heygen.com")
_NEW_SESSION_PATH: str = "/v1/streaming.new"
_TASK_PATH: str = "/v1/streaming.task"
_STOP_SESSION_PATH: str = "/v1/streaming.stop"

_DEFAULT_TIMEOUT_SECONDS: float = 30.0


@dataclass(frozen=True)
class HeyGenSession:
    """Handle for an active HeyGen streaming-avatar session.

    Attributes:
        session_id: Opaque session identifier returned by HeyGen.
        avatar_id: The HeyGen avatar pose id used for the session.
        voice_id: The HeyGen voice id used for the session.
        sdp_offer: WebRTC SDP offer the front-end will use to attach to
            the live stream. Opaque to this module.
        ice_servers: ICE server config passed through to the front-end.
    """

    session_id: str
    avatar_id: str
    voice_id: str
    sdp_offer: str | None
    ice_servers: list[dict[str, Any]]


class HeyGenClientError(RuntimeError):
    """Raised when a HeyGen API call fails or returns an unexpected payload."""


class HeyGenClient:
    """Minimal async HeyGen Streaming Avatar client.

    The client is stateless across instances; each ``create_session`` call
    returns a fresh :class:`HeyGenSession` you must thread through later
    ``speak`` and ``close`` calls.

    Args:
        api_key: HeyGen API key. Defaults to the ``HEYGEN_API_KEY`` env var.
        base_url: Override for the HeyGen base URL (used in tests).
        timeout_seconds: Per-request timeout. Defaults to 30s.

    Raises:
        HeyGenClientError: If no API key is available.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout_seconds: float = _DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        resolved_key = api_key or os.getenv("HEYGEN_API_KEY")
        if not resolved_key:
            raise HeyGenClientError(
                "HEYGEN_API_KEY is not set; cannot construct HeyGenClient."
            )
        self._api_key: str = resolved_key
        self._base_url: str = (base_url or _HEYGEN_BASE_URL).rstrip("/")
        self._timeout_seconds: float = timeout_seconds

    # ---- public API -------------------------------------------------------

    async def create_session(
        self,
        avatar_id: str,
        voice_id: str,
        quality: str = "high",
    ) -> HeyGenSession:
        """Open a new streaming session for the given avatar + voice.

        Args:
            avatar_id: HeyGen avatar pose id (e.g. ``"Wayne_20240711"``).
            voice_id: HeyGen voice id (e.g. ``"male_low_pitch_indian"``).
            quality: Stream quality bucket (``"low"``, ``"medium"``,
                ``"high"``). Defaults to ``"high"``.

        Returns:
            A populated :class:`HeyGenSession`.

        Raises:
            HeyGenClientError: On any non-2xx response or malformed payload.
        """
        payload = {
            "avatar_id": avatar_id,
            "voice": {"voice_id": voice_id},
            "quality": quality,
        }
        data = await self._post(_NEW_SESSION_PATH, payload)
        try:
            return HeyGenSession(
                session_id=data["session_id"],
                avatar_id=avatar_id,
                voice_id=voice_id,
                sdp_offer=data.get("sdp"),
                ice_servers=list(data.get("ice_servers2") or data.get("ice_servers") or []),
            )
        except KeyError as exc:
            raise HeyGenClientError(
                f"HeyGen new-session response missing field: {exc!r}; payload: {data!r}"
            ) from exc

    async def speak(self, session: HeyGenSession, text: str) -> None:
        """Push a line for the avatar to speak in the active session.

        Args:
            session: Session returned by :meth:`create_session`.
            text: What Vikram should say next.

        Raises:
            HeyGenClientError: On any non-2xx response.
        """
        payload = {
            "session_id": session.session_id,
            "text": text,
            "task_type": "talk",
        }
        await self._post(_TASK_PATH, payload)

    async def close(self, session: HeyGenSession) -> None:
        """Tear down the streaming session.

        Errors on close are swallowed and re-raised as
        :class:`HeyGenClientError` -- callers typically run this in a
        ``finally`` block.

        Args:
            session: Session returned by :meth:`create_session`.
        """
        payload = {"session_id": session.session_id}
        await self._post(_STOP_SESSION_PATH, payload)

    # ---- internals --------------------------------------------------------

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        """POST a JSON payload to HeyGen and return the parsed ``data`` dict.

        HeyGen wraps successful responses as ``{"code": 100, "data": {...}}``
        and errors as ``{"code": <non-100>, "message": "..."}``. We unwrap
        and convert errors into :class:`HeyGenClientError`.
        """
        url = f"{self._base_url}{path}"
        headers = {
            "X-Api-Key": self._api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
            response = await client.post(url, json=payload, headers=headers)

        if response.status_code >= 400:
            raise HeyGenClientError(
                f"HeyGen {path} failed: HTTP {response.status_code} -- "
                f"{response.text[:500]}"
            )

        try:
            body = response.json()
        except ValueError as exc:
            raise HeyGenClientError(
                f"HeyGen {path} returned non-JSON body: {response.text[:500]!r}"
            ) from exc

        # HeyGen's success code is 100; everything else is an error.
        code = body.get("code")
        if code is not None and code != 100:
            raise HeyGenClientError(
                f"HeyGen {path} returned error code {code}: {body.get('message')!r}"
            )

        data = body.get("data")
        if not isinstance(data, dict):
            # Some endpoints (e.g. stop) return an empty data payload; treat
            # that as success.
            return {}
        return data
