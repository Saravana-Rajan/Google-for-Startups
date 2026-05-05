"""Repository for the ``refined_jds`` collection."""

from __future__ import annotations

from backend.db.repositories._base import BaseRepository
from backend.db.schema import RefinedJD


class RefinedJDRepository(BaseRepository[RefinedJD]):
    """CRUD wrapper for ``RefinedJD`` documents.

    Written by the JD Refiner agent; read by the Sourcer, Resume Scorer
    and MCQ generators to drive their behaviour.
    """

    collection_name = "refined_jds"
    model_cls = RefinedJD


__all__: list[str] = ["RefinedJDRepository"]
