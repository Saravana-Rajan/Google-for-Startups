"""FastAPI HTTP surface for HireJays.

This package wires the agent layer (``agents.*``) and the persistence
layer (``backend.db.*``) into a small, well-typed REST API the Next.js
frontend consumes. Routers live in this package, request/response
contracts in ``backend.api.models``, and shared dependency injection
in ``backend.api.dependencies``.
"""

from __future__ import annotations

__all__: list[str] = []
