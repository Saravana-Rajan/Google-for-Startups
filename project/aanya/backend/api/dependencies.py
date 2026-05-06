"""FastAPI dependency-injection helpers.

Each ``get_*`` function returns a singleton or per-request instance of a
collaborator. Routers declare their requirements via ``Depends`` so the
test suite can override them with stubs / fakes via
``app.dependency_overrides``.

The Firestore client is cached at the module level (see
``backend.db.firestore_client.get_db``); the repository instances are
constructed per call because they are tiny wrappers around the client
and trivial to allocate.
"""

from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING, Any

from backend.db.firestore_client import get_db
from backend.db.repositories import (
    ApplicationRepository,
    AssetRepository,
    AuditEventRepository,
    CandidateRepository,
    CheatFlagRepository,
    DocumentRepository,
    GeneratedTestRepository,
    JobRepository,
    OfferRepository,
    RefinedJDRepository,
    RoundRepository,
)

if TYPE_CHECKING:  # pragma: no cover - typing only
    from google.cloud import firestore


# ---------------------------------------------------------------------------
# Firestore client
# ---------------------------------------------------------------------------


def get_firestore_client() -> "firestore.Client":
    """Return the cached Firestore client.

    Wrapped as a function (rather than imported directly) so tests can
    override the dependency without monkey-patching the module-level
    ``get_db`` cache.

    Returns:
        Configured Firestore client (real or emulator-backed).
    """

    return get_db()


# ---------------------------------------------------------------------------
# Repository getters
# ---------------------------------------------------------------------------


def get_job_repo(db: Any = None) -> JobRepository:
    """Return a ``JobRepository`` bound to the active Firestore client.

    Args:
        db: Optional Firestore client; if ``None`` the cached singleton
            from :func:`get_firestore_client` is used. The argument
            exists so router-level ``Depends(get_firestore_client)``
            chains compose cleanly.

    Returns:
        Repository instance.
    """

    return JobRepository(db or get_firestore_client())


def get_refined_jd_repo(db: Any = None) -> RefinedJDRepository:
    """Return a ``RefinedJDRepository`` instance."""

    return RefinedJDRepository(db or get_firestore_client())


def get_candidate_repo(db: Any = None) -> CandidateRepository:
    """Return a ``CandidateRepository`` instance."""

    return CandidateRepository(db or get_firestore_client())


def get_application_repo(db: Any = None) -> ApplicationRepository:
    """Return an ``ApplicationRepository`` instance."""

    return ApplicationRepository(db or get_firestore_client())


def get_round_repo(db: Any = None) -> RoundRepository:
    """Return a ``RoundRepository`` instance."""

    return RoundRepository(db or get_firestore_client())


def get_asset_repo(db: Any = None) -> AssetRepository:
    """Return an ``AssetRepository`` instance."""

    return AssetRepository(db or get_firestore_client())


def get_cheat_flag_repo(db: Any = None) -> CheatFlagRepository:
    """Return a ``CheatFlagRepository`` instance."""

    return CheatFlagRepository(db or get_firestore_client())


def get_document_repo(db: Any = None) -> DocumentRepository:
    """Return a ``DocumentRepository`` instance."""

    return DocumentRepository(db or get_firestore_client())


def get_offer_repo(db: Any = None) -> OfferRepository:
    """Return an ``OfferRepository`` instance."""

    return OfferRepository(db or get_firestore_client())


def get_audit_repo(db: Any = None) -> AuditEventRepository:
    """Return an ``AuditEventRepository`` instance."""

    return AuditEventRepository(db or get_firestore_client())


def get_generated_test_repo(db: Any = None) -> GeneratedTestRepository:
    """Return a ``GeneratedTestRepository`` instance.

    Used by the per-job test-generation endpoint to cache MCQ + coding
    papers so the LLM is invoked once per role rather than once per
    candidate.
    """

    return GeneratedTestRepository(db or get_firestore_client())


# ---------------------------------------------------------------------------
# GCS client (optional — used by the resume upload endpoint)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def get_storage_bucket(bucket_name: str = "hiring-platform-475109") -> Any:
    """Return a cached ``google.cloud.storage`` bucket reference.

    Args:
        bucket_name: GCS bucket id; defaults to the project demo bucket.

    Returns:
        ``Bucket`` object, or ``None`` if the storage SDK / credentials
        are unavailable in this environment (typical for unit tests and
        the local emulator).
    """

    try:
        from google.cloud import storage  # noqa: WPS433 - intentional local
    except Exception:  # pragma: no cover - missing optional dependency
        return None
    try:
        client = storage.Client()
        return client.bucket(bucket_name)
    except Exception:  # pragma: no cover - missing credentials
        return None


# ---------------------------------------------------------------------------
# Agent runners
# ---------------------------------------------------------------------------


def get_agent_runners() -> Any:
    """Return the agent-runner module (a module-as-namespace).

    Returns:
        The ``backend.api.agent_runners`` module so routers can call
        ``runners.refine_jd(...)``, ``runners.run_sourcer(...)``, etc.
        Wrapped in ``Depends`` so tests can override the whole agent
        layer with a single ``app.dependency_overrides`` entry.
    """

    from backend.api import agent_runners  # local import — keeps test seams clean

    return agent_runners


__all__: list[str] = [
    "get_firestore_client",
    "get_job_repo",
    "get_refined_jd_repo",
    "get_candidate_repo",
    "get_application_repo",
    "get_round_repo",
    "get_asset_repo",
    "get_cheat_flag_repo",
    "get_document_repo",
    "get_offer_repo",
    "get_audit_repo",
    "get_generated_test_repo",
    "get_storage_bucket",
    "get_agent_runners",
]
