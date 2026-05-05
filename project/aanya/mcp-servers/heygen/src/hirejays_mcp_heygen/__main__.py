"""Entry point for the HireJays HeyGen MCP server.

Usage:
    python -m hirejays_mcp_heygen --transport stdio
    python -m hirejays_mcp_heygen --transport http --port 9001
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from .server import build_server, load_config_from_env


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stderr,
    )


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="hirejays-mcp-heygen",
        description="HireJays MCP server wrapping the HeyGen Streaming Avatar API.",
    )
    parser.add_argument(
        "--transport",
        choices=("stdio", "http"),
        default="stdio",
        help="Transport to expose the MCP server on (default: stdio).",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Bind host for HTTP transport (default: 0.0.0.0).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=9001,
        help="Bind port for HTTP transport (default: 9001).",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    return parser.parse_args(argv)


async def _serve_stdio() -> None:
    """Run the server over the MCP stdio transport."""
    from mcp.server.stdio import stdio_server

    server = build_server()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def _serve_http(host: str, port: int) -> None:
    """Run the server over the MCP Streamable HTTP transport."""
    import contextlib

    import uvicorn
    from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
    from starlette.applications import Starlette
    from starlette.routing import Mount

    server = build_server()
    session_manager = StreamableHTTPSessionManager(app=server, json_response=False)

    async def handle_streamable_http(scope, receive, send):  # type: ignore[no-untyped-def]
        await session_manager.handle_request(scope, receive, send)

    @contextlib.asynccontextmanager
    async def lifespan(app: Starlette):  # type: ignore[no-untyped-def]
        async with session_manager.run():
            yield

    app = Starlette(
        debug=False,
        routes=[Mount("/mcp", app=handle_streamable_http)],
        lifespan=lifespan,
    )
    uvicorn.run(app, host=host, port=port, log_level="info")


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns process exit code."""
    args = _parse_args(argv)
    _configure_logging(args.verbose)

    cfg = load_config_from_env()
    mode = "stub" if cfg.stub_mode else "live"
    logging.getLogger("hirejays.mcp.heygen").info(
        "Starting HeyGen MCP server transport=%s mode=%s", args.transport, mode
    )

    if args.transport == "stdio":
        asyncio.run(_serve_stdio())
    else:
        _serve_http(args.host, args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
