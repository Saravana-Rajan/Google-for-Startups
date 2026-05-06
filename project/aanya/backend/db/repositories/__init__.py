"""HireJays repository layer — one class per Firestore collection.

Re-exports every concrete repo so callers can write::

    from backend.db.repositories import JobRepository
"""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.repositories.application_repo import ApplicationRepository
from backend.db.repositories.asset_repo import AssetRepository
from backend.db.repositories.audit_event_repo import AuditEventRepository
from backend.db.repositories.candidate_repo import CandidateRepository
from backend.db.repositories.cheat_flag_repo import CheatFlagRepository
from backend.db.repositories.document_repo import DocumentRepository
from backend.db.repositories.generated_test_repo import GeneratedTestRepository
from backend.db.repositories.job_repo import JobRepository
from backend.db.repositories.offer_repo import OfferRepository
from backend.db.repositories.refined_jd_repo import RefinedJDRepository
from backend.db.repositories.round_repo import RoundRepository

__all__: list[str] = [
    "BaseRepository",
    "ApplicationRepository",
    "AssetRepository",
    "AuditEventRepository",
    "CandidateRepository",
    "CheatFlagRepository",
    "DocumentRepository",
    "GeneratedTestRepository",
    "JobRepository",
    "OfferRepository",
    "RefinedJDRepository",
    "RoundRepository",
]
