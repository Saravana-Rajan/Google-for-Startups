"""Async Cloud Storage client for offer-letter PDFs (with local fallback).

When ``google-cloud-storage`` is importable AND the runtime can resolve
application-default credentials, the PDF is uploaded to the configured
``STORAGE_BUCKET`` (default ``hiring-platform-475109``) under the
provided object path and a ``gs://...`` URL is returned.

When either the import or the credential resolution fails, the function
falls back to writing the PDF under the project's local
``data/offers/<object_path>`` directory and returns a ``file://`` URL.
This makes local development and CI possible without GCS authentication
while keeping the production code path identical.
"""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

_DEFAULT_BUCKET = "hiring-platform-475109"


def _project_root() -> Path:
    """Locate the project root (the ``aanya/`` package parent).

    Returns:
        The absolute path to the project's root directory.
    """
    # agents/offer_generator/storage_client.py -> aanya/
    return Path(__file__).resolve().parents[2]


def _local_data_dir() -> Path:
    """Resolve the local fallback directory for offer PDFs.

    Honours ``AANYA_DATA_DIR`` if set so tests can sandbox writes.

    Returns:
        Absolute :class:`Path` to the offers data directory (created if
        missing).
    """
    override = os.getenv("AANYA_DATA_DIR", "").strip()
    base = Path(override) if override else _project_root() / "data"
    target = base / "offers"
    target.mkdir(parents=True, exist_ok=True)
    return target


def _write_local_sync(pdf_bytes: bytes, object_path: str) -> str:
    """Write the PDF to the local fallback directory.

    Args:
        pdf_bytes: Raw PDF bytes.
        object_path: The same relative path that would be used in GCS,
            e.g. ``offers/cand-001/offer-abc.pdf``.

    Returns:
        A ``file://`` URL pointing to the written file.
    """
    base = _local_data_dir()
    # ``object_path`` may already start with "offers/"; strip the leading
    # segment so we don't end up with data/offers/offers/...
    relative = object_path
    if relative.startswith("offers/"):
        relative = relative[len("offers/") :]
    target = base / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(pdf_bytes)
    return f"file://{target.resolve().as_posix()}"


def _upload_to_gcs_sync(pdf_bytes: bytes, bucket_name: str, object_path: str) -> str:
    """Synchronously upload bytes to GCS.

    Args:
        pdf_bytes: Raw PDF bytes.
        bucket_name: Target GCS bucket name.
        object_path: Object path inside the bucket.

    Returns:
        A ``gs://<bucket>/<object_path>`` URL.

    Raises:
        Exception: Any underlying client error (caller decides whether
            to fall back to local mode).
    """
    # Imported lazily so the module loads even when google-cloud-storage
    # is not installed.
    from google.cloud import storage  # type: ignore[import-not-found]

    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(object_path)
    blob.upload_from_string(pdf_bytes, content_type="application/pdf")
    return f"gs://{bucket_name}/{object_path}"


async def upload_pdf_to_gcs(pdf_bytes: bytes, object_path: str) -> str:
    """Upload an offer-letter PDF to Cloud Storage (or the local fallback).

    Args:
        pdf_bytes: Raw bytes of the rendered offer-letter PDF.
        object_path: Object path inside the bucket. Convention:
            ``offers/<candidate_id>/<offer_id>.pdf``.

    Returns:
        A storage URL. In production: ``gs://<bucket>/<object_path>``.
        In local-fallback mode: ``file:///abs/path/...pdf``.
    """
    bucket_name = os.getenv("STORAGE_BUCKET", _DEFAULT_BUCKET).strip() or _DEFAULT_BUCKET
    try:
        return await asyncio.to_thread(
            _upload_to_gcs_sync,
            pdf_bytes,
            bucket_name,
            object_path,
        )
    except Exception as exc:
        logger.warning(
            "[offer_generator:GCS_FALLBACK] could not upload to gs://%s/%s "
            "(%r); writing locally instead.",
            bucket_name,
            object_path,
            exc,
        )
        return await asyncio.to_thread(_write_local_sync, pdf_bytes, object_path)
