"""HireJays backend package.

Houses the FastAPI HTTP layer (``backend.api``), service-layer
orchestrators (``backend.services``) and the Firestore persistence layer
(``backend.db``). The HTTP layer is the single ingress point the Next.js
frontend (and any external integration) talks to; everything below it
is deliberately framework-agnostic so the same code can be exercised by
unit tests without spinning up uvicorn.
"""

from __future__ import annotations

__version__: str = "0.1.0"

__all__: list[str] = ["__version__"]
