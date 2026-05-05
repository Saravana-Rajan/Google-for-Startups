"""Cached Firestore client factory.

This module is the only place in HireJays that constructs a
``google.cloud.firestore.Client``. Every repository takes the client as
a constructor argument so unit tests can pass in a stub or fake without
touching the network.

Environment variables consumed:
    GCP_PROJECT_ID:     Target Google Cloud project (required in prod).
    FIRESTORE_DATABASE: Firestore database id, defaults to ``(default)``.
    FIRESTORE_EMULATOR_HOST:
        If set (e.g. ``localhost:8080``), the underlying gRPC client
        autoroutes to the local emulator and skips real GCP auth. We
        still honour ``GCP_PROJECT_ID`` so the emulator partitions data
        correctly.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - typing only
    from google.cloud import firestore


_DEFAULT_DATABASE: str = "(default)"


def _resolve_project_id() -> str:
    """Read ``GCP_PROJECT_ID`` from the environment.

    Falls back to the HireJays hackathon project id when the variable is
    unset; this keeps local scripts working without a ``.env`` file but
    Cloud Run deployments should always supply the env var explicitly.

    Returns:
        Google Cloud project id string.
    """

    return os.getenv("GCP_PROJECT_ID", "gemini-enterprise-475109")


def _resolve_database() -> str:
    """Read ``FIRESTORE_DATABASE`` from the environment.

    Returns:
        Firestore database id, defaulting to ``(default)``.
    """

    return os.getenv("FIRESTORE_DATABASE", _DEFAULT_DATABASE)


@lru_cache(maxsize=1)
def get_db() -> "firestore.Client":
    """Return a cached singleton Firestore client.

    The client is constructed lazily on first call so importing this
    module never triggers a network handshake. ``functools.lru_cache``
    keeps a single instance for the lifetime of the process — Firestore
    clients are thread-safe and gRPC channels are expensive to recreate.

    When ``FIRESTORE_EMULATOR_HOST`` is set the underlying SDK
    automatically routes traffic to the emulator; we do not need any
    additional configuration here.

    Returns:
        Configured ``google.cloud.firestore.Client`` instance.
    """

    # Imported lazily so this module can be imported in environments
    # (e.g. unit tests, schema-only tooling) where the firestore SDK
    # has not been installed.
    from google.cloud import firestore  # noqa: WPS433 — intentional local import

    project_id = _resolve_project_id()
    database = _resolve_database()

    if os.getenv("FIRESTORE_EMULATOR_HOST"):
        # Emulator mode: pass the project id but skip credentials.
        return firestore.Client(project=project_id, database=database)

    return firestore.Client(project=project_id, database=database)


def reset_client_cache() -> None:
    """Drop the cached Firestore client.

    Useful for tests that swap environment variables between cases.
    """

    get_db.cache_clear()


__all__: list[str] = ["get_db", "reset_client_cache"]
