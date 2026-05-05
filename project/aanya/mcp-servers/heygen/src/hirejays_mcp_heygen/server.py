"""HeyGen Streaming Avatar MCP server.

This module implements a standards-compliant Model Context Protocol (MCP)
server that wraps the HeyGen v2 Streaming Avatar API. It is consumed by
HireJays' ADK avatar interviewer agents (Arjun / Vikram / Ananya) so they
can open streaming sessions, drive lip-synced speech, list avatars/voices
and tear sessions down through the standard MCP tool-calling protocol.

HeyGen v2 endpoints used (see https://docs.heygen.com/reference/streaming-avatar-api):
    POST   https://api.heygen.com/v1/streaming.new           -> create session
    POST   https://api.heygen.com/v1/streaming.start         -> start session
    POST   https://api.heygen.com/v1/streaming.task          -> speak (talk/repeat)
    POST   https://api.heygen.com/v1/streaming.stop          -> close session
    GET    https://api.heygen.com/v1/streaming.list          -> session listing/status
    GET    https://api.heygen.com/v2/avatars                 -> list avatars
    GET    https://api.heygen.com/v2/voices                  -> list voices

Authentication: bearer-style ``X-Api-Key`` header sourced from the
``HEYGEN_API_KEY`` environment variable. When the env var is empty, the
server runs in "stub mode": every tool returns a synthetic but
well-shaped payload (with prefixed identifiers like ``stub-heygen-XXXX``)
so demos can run without burning HeyGen quota. Every stub call is logged.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from dataclasses import dataclass
from typing import Any

import httpx
from mcp.server.lowlevel import Server
from mcp.types import TextContent, Tool

logger = logging.getLogger("hirejays.mcp.heygen")

HEYGEN_API_BASE = "https://api.heygen.com"
DEFAULT_TIMEOUT_SECONDS = 30.0


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HeyGenConfig:
    """Runtime configuration for the HeyGen MCP server.

    Attributes:
        api_key: HeyGen API key. Empty string activates stub mode.
        api_base: HeyGen API base URL (kept overridable for tests).
        timeout: HTTP timeout for outbound HeyGen calls in seconds.
    """

    api_key: str
    api_base: str = HEYGEN_API_BASE
    timeout: float = DEFAULT_TIMEOUT_SECONDS

    @property
    def stub_mode(self) -> bool:
        """Whether the server is running in stub (no live HTTP) mode."""
        return not bool(self.api_key)


def load_config_from_env() -> HeyGenConfig:
    """Build a :class:`HeyGenConfig` from the process environment.

    Returns:
        A populated configuration. ``HEYGEN_API_KEY`` may be empty, in
        which case the server runs in stub mode.
    """
    return HeyGenConfig(
        api_key=os.environ.get("HEYGEN_API_KEY", "").strip(),
        api_base=os.environ.get("HEYGEN_API_BASE", HEYGEN_API_BASE).rstrip("/"),
        timeout=float(os.environ.get("HEYGEN_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS)),
    )


# ---------------------------------------------------------------------------
# Tool schemas (JSON Schema for MCP)
# ---------------------------------------------------------------------------


TOOL_SCHEMAS: list[Tool] = [
    Tool(
        name="heygen.create_streaming_session",
        description=(
            "Open a new HeyGen streaming avatar session and return the LiveKit "
            "connection details the client needs to render the avatar video. "
            "Call this once at the start of an interview before invoking heygen.speak."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "avatar_id": {
                    "type": "string",
                    "description": "HeyGen avatar identifier (see heygen.list_avatars).",
                },
                "voice_id": {
                    "type": "string",
                    "description": "HeyGen voice identifier (see heygen.list_voices).",
                },
                "quality": {
                    "type": "string",
                    "enum": ["low", "medium", "high"],
                    "default": "high",
                    "description": "Streaming quality preset.",
                },
            },
            "required": ["avatar_id", "voice_id"],
            "additionalProperties": False,
        },
    ),
    Tool(
        name="heygen.speak",
        description=(
            "Send text for the avatar to speak inside an open streaming session. "
            "Use task_type='talk' for natural LLM-driven speech, or 'repeat' to "
            "speak the literal text without paraphrasing."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session id returned from heygen.create_streaming_session.",
                },
                "text": {
                    "type": "string",
                    "description": "The text the avatar should speak.",
                },
                "task_type": {
                    "type": "string",
                    "enum": ["talk", "repeat"],
                    "default": "talk",
                    "description": "Speech mode.",
                },
            },
            "required": ["session_id", "text"],
            "additionalProperties": False,
        },
    ),
    Tool(
        name="heygen.list_avatars",
        description=(
            "List the HeyGen streaming avatars available to this account. "
            "Returns avatar_id, display name, gender, default voice id and a preview URL."
        ),
        inputSchema={
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    ),
    Tool(
        name="heygen.list_voices",
        description=(
            "List the HeyGen voices available to this account, including language "
            "and a short preview URL. Use to pick voice_id for create_streaming_session."
        ),
        inputSchema={
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    ),
    Tool(
        name="heygen.close_session",
        description=(
            "Close an open HeyGen streaming session. Always call this at the end of "
            "an interview to release HeyGen quota."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session id returned from heygen.create_streaming_session.",
                },
            },
            "required": ["session_id"],
            "additionalProperties": False,
        },
    ),
    Tool(
        name="heygen.get_session_status",
        description=(
            "Check whether a HeyGen streaming session is still live and report its "
            "current quality and viewer count. Useful for health checks and reconnects."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "string",
                    "description": "Session id returned from heygen.create_streaming_session.",
                },
            },
            "required": ["session_id"],
            "additionalProperties": False,
        },
    ),
]


# ---------------------------------------------------------------------------
# HeyGen client (real + stub)
# ---------------------------------------------------------------------------


class HeyGenClient:
    """Thin async client over the HeyGen v1/v2 streaming endpoints.

    When :attr:`HeyGenConfig.stub_mode` is true, the client returns
    deterministic synthetic payloads instead of issuing real HTTP calls.
    """

    def __init__(self, config: HeyGenConfig, http: httpx.AsyncClient | None = None) -> None:
        """Initialize the client.

        Args:
            config: Runtime configuration.
            http: Optional pre-built ``httpx.AsyncClient`` (mainly for tests).
        """
        self._config = config
        self._http = http

    # -- internal helpers ------------------------------------------------

    def _headers(self) -> dict[str, str]:
        return {
            "X-Api-Key": self._config.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Issue an HTTP call to the HeyGen API and return the parsed body.

        Args:
            method: HTTP verb.
            path: Path under :attr:`HeyGenConfig.api_base`.
            json_body: Optional JSON request body.
            params: Optional query string parameters.

        Returns:
            The decoded JSON response body.

        Raises:
            httpx.HTTPStatusError: If HeyGen returns a non-2xx status.
        """
        url = f"{self._config.api_base}{path}"
        client = self._http or httpx.AsyncClient(timeout=self._config.timeout)
        owns_client = self._http is None
        try:
            resp = await client.request(
                method,
                url,
                json=json_body,
                params=params,
                headers=self._headers(),
            )
            resp.raise_for_status()
            return resp.json()
        finally:
            if owns_client:
                await client.aclose()

    # -- stub helpers ----------------------------------------------------

    @staticmethod
    def _stub_id(prefix: str) -> str:
        return f"stub-heygen-{prefix}-{uuid.uuid4().hex[:8]}"

    # -- tool implementations -------------------------------------------

    async def create_streaming_session(
        self, avatar_id: str, voice_id: str, quality: str = "high"
    ) -> dict[str, Any]:
        """Open a streaming session and return LiveKit connection details."""
        if self._config.stub_mode:
            session_id = self._stub_id("sess")
            logger.info(
                "[stub] create_streaming_session avatar_id=%s voice_id=%s quality=%s -> %s",
                avatar_id,
                voice_id,
                quality,
                session_id,
            )
            return {
                "session_id": session_id,
                "livekit_url": f"wss://stub.livekit.cloud/{session_id}",
                "livekit_token": f"stub-livekit-token-{uuid.uuid4().hex}",
            }

        new_resp = await self._request(
            "POST",
            "/v1/streaming.new",
            json_body={
                "avatar_id": avatar_id,
                "voice": {"voice_id": voice_id},
                "quality": quality,
                "version": "v2",
            },
        )
        data = new_resp.get("data", new_resp)
        session_id = data.get("session_id") or data.get("id") or ""

        # HeyGen requires an explicit start after .new for some account tiers.
        await self._request(
            "POST",
            "/v1/streaming.start",
            json_body={"session_id": session_id},
        )
        return {
            "session_id": session_id,
            "livekit_url": data.get("url") or data.get("livekit_url") or "",
            "livekit_token": data.get("access_token") or data.get("livekit_token") or "",
        }

    async def speak(
        self, session_id: str, text: str, task_type: str = "talk"
    ) -> dict[str, Any]:
        """Drive the avatar to speak ``text`` in an existing session."""
        if self._config.stub_mode:
            task_id = self._stub_id("task")
            logger.info(
                "[stub] speak session_id=%s task_type=%s text=%r -> %s",
                session_id,
                task_type,
                text[:60],
                task_id,
            )
            return {"task_id": task_id, "status": "queued"}

        body = await self._request(
            "POST",
            "/v1/streaming.task",
            json_body={
                "session_id": session_id,
                "text": text,
                "task_type": task_type,
            },
        )
        data = body.get("data", body)
        return {
            "task_id": data.get("task_id", ""),
            "status": data.get("status", "queued"),
        }

    async def list_avatars(self) -> dict[str, Any]:
        """Return the available HeyGen streaming avatars."""
        if self._config.stub_mode:
            logger.info("[stub] list_avatars")
            return {
                "avatars": [
                    {
                        "avatar_id": "stub-avatar-arjun",
                        "name": "Arjun (stub)",
                        "gender": "male",
                        "default_voice_id": "stub-voice-en-in-male",
                        "preview_url": "https://stub.heygen.com/preview/arjun.mp4",
                    },
                    {
                        "avatar_id": "stub-avatar-vikram",
                        "name": "Vikram (stub)",
                        "gender": "male",
                        "default_voice_id": "stub-voice-en-in-male-2",
                        "preview_url": "https://stub.heygen.com/preview/vikram.mp4",
                    },
                    {
                        "avatar_id": "stub-avatar-ananya",
                        "name": "Ananya (stub)",
                        "gender": "female",
                        "default_voice_id": "stub-voice-en-in-female",
                        "preview_url": "https://stub.heygen.com/preview/ananya.mp4",
                    },
                ]
            }

        body = await self._request("GET", "/v2/avatars")
        raw = body.get("data", {}).get("avatars") or body.get("avatars") or []
        avatars = [
            {
                "avatar_id": a.get("avatar_id") or a.get("id", ""),
                "name": a.get("avatar_name") or a.get("name", ""),
                "gender": a.get("gender", ""),
                "default_voice_id": a.get("default_voice_id", ""),
                "preview_url": a.get("preview_video_url") or a.get("preview_url", ""),
            }
            for a in raw
        ]
        return {"avatars": avatars}

    async def list_voices(self) -> dict[str, Any]:
        """Return the available HeyGen voices."""
        if self._config.stub_mode:
            logger.info("[stub] list_voices")
            return {
                "voices": [
                    {
                        "voice_id": "stub-voice-en-in-male",
                        "name": "Arjun Voice (stub)",
                        "gender": "male",
                        "language": "en-IN",
                        "preview_url": "https://stub.heygen.com/voice/arjun.mp3",
                    },
                    {
                        "voice_id": "stub-voice-en-in-female",
                        "name": "Ananya Voice (stub)",
                        "gender": "female",
                        "language": "en-IN",
                        "preview_url": "https://stub.heygen.com/voice/ananya.mp3",
                    },
                ]
            }

        body = await self._request("GET", "/v2/voices")
        raw = body.get("data", {}).get("voices") or body.get("voices") or []
        voices = [
            {
                "voice_id": v.get("voice_id") or v.get("id", ""),
                "name": v.get("name", ""),
                "gender": v.get("gender", ""),
                "language": v.get("language") or v.get("language_code", ""),
                "preview_url": v.get("preview_audio") or v.get("preview_url", ""),
            }
            for v in raw
        ]
        return {"voices": voices}

    async def close_session(self, session_id: str) -> dict[str, Any]:
        """Close an open streaming session."""
        if self._config.stub_mode:
            logger.info("[stub] close_session session_id=%s", session_id)
            return {"closed": True}

        await self._request(
            "POST",
            "/v1/streaming.stop",
            json_body={"session_id": session_id},
        )
        return {"closed": True}

    async def get_session_status(self, session_id: str) -> dict[str, Any]:
        """Return the current status of a streaming session."""
        if self._config.stub_mode:
            logger.info("[stub] get_session_status session_id=%s", session_id)
            return {"status": "active", "quality": "high", "viewers": 1}

        body = await self._request(
            "GET",
            "/v1/streaming.list",
            params={"session_id": session_id},
        )
        sessions = body.get("data", {}).get("sessions") or body.get("sessions") or []
        match = next(
            (s for s in sessions if s.get("session_id") == session_id),
            sessions[0] if sessions else {},
        )
        return {
            "status": match.get("status", "unknown"),
            "quality": match.get("quality", ""),
            "viewers": int(match.get("viewers", 0) or 0),
        }


# ---------------------------------------------------------------------------
# MCP server wiring
# ---------------------------------------------------------------------------


def build_server(
    config: HeyGenConfig | None = None,
    client: HeyGenClient | None = None,
) -> Server:
    """Construct the MCP :class:`Server` with all HeyGen tools registered.

    Args:
        config: Optional pre-built configuration. Defaults to env-driven config.
        client: Optional pre-built client (mainly for tests).

    Returns:
        A configured ``mcp.server.lowlevel.Server`` instance ready to be
        served over stdio or Streamable HTTP.
    """
    cfg = config or load_config_from_env()
    heygen = client or HeyGenClient(cfg)

    server: Server = Server("hirejays-mcp-heygen")

    @server.list_tools()
    async def _list_tools() -> list[Tool]:
        return list(TOOL_SCHEMAS)

    @server.call_tool()
    async def _call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
        logger.debug("call_tool name=%s args=%s stub=%s", name, arguments, cfg.stub_mode)
        try:
            if name == "heygen.create_streaming_session":
                result = await heygen.create_streaming_session(
                    avatar_id=arguments["avatar_id"],
                    voice_id=arguments["voice_id"],
                    quality=arguments.get("quality", "high"),
                )
            elif name == "heygen.speak":
                result = await heygen.speak(
                    session_id=arguments["session_id"],
                    text=arguments["text"],
                    task_type=arguments.get("task_type", "talk"),
                )
            elif name == "heygen.list_avatars":
                result = await heygen.list_avatars()
            elif name == "heygen.list_voices":
                result = await heygen.list_voices()
            elif name == "heygen.close_session":
                result = await heygen.close_session(session_id=arguments["session_id"])
            elif name == "heygen.get_session_status":
                result = await heygen.get_session_status(
                    session_id=arguments["session_id"]
                )
            else:
                return [
                    TextContent(
                        type="text",
                        text=json.dumps({"error": f"unknown tool: {name}"}),
                    )
                ]
            return [TextContent(type="text", text=json.dumps(result))]
        except KeyError as exc:
            return [
                TextContent(
                    type="text",
                    text=json.dumps({"error": f"missing required argument: {exc.args[0]}"}),
                )
            ]
        except httpx.HTTPStatusError as exc:
            return [
                TextContent(
                    type="text",
                    text=json.dumps(
                        {
                            "error": "heygen_http_error",
                            "status_code": exc.response.status_code,
                            "detail": exc.response.text[:500],
                        }
                    ),
                )
            ]
        except Exception as exc:  # noqa: BLE001 - surface to MCP client cleanly
            logger.exception("Unhandled error in tool %s", name)
            return [
                TextContent(
                    type="text",
                    text=json.dumps({"error": str(exc), "type": exc.__class__.__name__}),
                )
            ]

    return server
