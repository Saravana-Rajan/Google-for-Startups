"""Service-layer orchestrators for the HireJays backend.

Routers are intentionally thin: they validate inputs and translate
between Pydantic request/response models. All multi-step orchestration
(JD refinement -> persistence -> sourcer fan-out, candidate -> resume
score -> application transition, etc.) lives in this package so the
behaviour is unit-testable without a running FastAPI app.
"""

from __future__ import annotations

__all__: list[str] = []
