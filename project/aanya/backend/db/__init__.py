"""HireJays data layer — Pydantic schemas, Firestore client, and repositories.

This package is the only sanctioned interface between HireJays agents and
Firestore. Agents import :mod:`backend.db.schema` for typed payloads and
:mod:`backend.db.repositories` for CRUD; nobody constructs a Firestore
client directly except :func:`backend.db.firestore_client.get_db`.
"""

from __future__ import annotations

from backend.db.firestore_client import get_db, reset_client_cache
from backend.db.repositories import (
    ApplicationRepository,
    AssetRepository,
    AuditEventRepository,
    BaseRepository,
    CandidateRepository,
    CheatFlagRepository,
    DocumentRepository,
    JobRepository,
    OfferRepository,
    RefinedJDRepository,
    RoundRepository,
)
from backend.db.schema import (
    Application,
    ApplicationStatus,
    Asset,
    AssetStatus,
    AssetType,
    AuditActor,
    AuditEvent,
    AuditTrailEvent,
    Candidate,
    CandidateSource,
    CandidateStatus,
    CheatFlag,
    CheatFlagSeverity,
    CheatFlagType,
    Document,
    DocumentType,
    FirestoreDocument,
    Job,
    JobStatus,
    Offer,
    OfferStatus,
    RefinedJD,
    Round,
    RoundDecision,
    RoundStatus,
    RoundType,
)

__all__: list[str] = [
    # Client
    "get_db",
    "reset_client_cache",
    # Schemas
    "Application",
    "ApplicationStatus",
    "Asset",
    "AssetStatus",
    "AssetType",
    "AuditActor",
    "AuditEvent",
    "AuditTrailEvent",
    "Candidate",
    "CandidateSource",
    "CandidateStatus",
    "CheatFlag",
    "CheatFlagSeverity",
    "CheatFlagType",
    "Document",
    "DocumentType",
    "FirestoreDocument",
    "Job",
    "JobStatus",
    "Offer",
    "OfferStatus",
    "RefinedJD",
    "Round",
    "RoundDecision",
    "RoundStatus",
    "RoundType",
    # Repositories
    "BaseRepository",
    "ApplicationRepository",
    "AssetRepository",
    "AuditEventRepository",
    "CandidateRepository",
    "CheatFlagRepository",
    "DocumentRepository",
    "JobRepository",
    "OfferRepository",
    "RefinedJDRepository",
    "RoundRepository",
]
