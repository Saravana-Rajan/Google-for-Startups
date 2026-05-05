"""HireJays MCP server wrapping the HeyGen Streaming Avatar API.

Exposes HeyGen capabilities (sessions, speak, avatars, voices) as MCP tools
so ADK avatar agents (Arjun / Vikram / Ananya) can drive a streaming avatar
through the standard Model Context Protocol tool-calling surface.
"""

from .server import build_server

__all__ = ["build_server"]
__version__ = "0.1.0"
