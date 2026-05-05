"""Firestore inventory adapter for the Asset Assigner.

Two layers of indirection sit between the orchestrator and Firestore:

1. A thin async surface (:func:`list_available`, :func:`atomic_assign`,
   :func:`get_inventory_summary`) that the agent helper calls. Every
   function is ``async`` so the orchestrator never blocks the event loop
   on a Firestore round-trip; the synchronous Firestore SDK calls are
   pushed onto the default thread executor with :func:`asyncio.to_thread`.

2. A stub-mode in-memory inventory that engages whenever the Firestore
   client cannot be reached (no credentials, network down, demo laptop
   on a plane). The stub maintains its own dict of fake assets that
   really decrements on each :func:`atomic_assign` call -- this is what
   powers the visually impressive "live stock count going down" demo.

The split keeps the orchestrator code pure async + side-effect-free
modulo this module, and makes unit-testing trivial via the ``set_*``
helpers below.
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, get_args

from .schemas import AssetTypeLiteral

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public exception
# ---------------------------------------------------------------------------


class AssetUnavailableError(RuntimeError):
    """Raised when an asset is no longer ``available`` at assign-time.

    Lets the orchestrator distinguish a "lost a race" error (retryable
    by picking a different item) from a structural failure (e.g. asset
    id does not exist).
    """


class AssetNotFoundError(RuntimeError):
    """Raised when an asset id has no Firestore (or stub) document."""


# ---------------------------------------------------------------------------
# Stub-mode in-memory inventory
# ---------------------------------------------------------------------------


@dataclass
class _StubAsset:
    """Tiny in-memory analogue of the ``Asset`` Firestore document.

    Mirrors the subset of fields the agent reads/writes; we deliberately
    avoid pulling in the full :class:`backend.db.schema.Asset` because
    importing it requires the ``pydantic`` validators to fire on every
    decrement and that slows the demo path noticeably.
    """

    id: str
    type: str
    serial_number: str
    brand: str
    model: str
    purchase_date: date
    status: str = "available"
    assigned_to_candidate_id: str | None = None
    assigned_at: datetime | None = None
    notes: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_public(self) -> dict[str, Any]:
        """Project the stub into the dict shape the picker LLM consumes."""

        return {
            "id": self.id,
            "type": self.type,
            "serial_number": self.serial_number,
            "brand": self.brand,
            "model": self.model,
            "purchase_date": self.purchase_date.isoformat(),
            "status": self.status,
            "assigned_to_candidate_id": self.assigned_to_candidate_id,
            "assigned_at": (
                self.assigned_at.isoformat() if self.assigned_at else None
            ),
            "notes": self.notes,
        }


# Initial stub inventory deliberately mirrors the seed data in
# ``backend/db/seed.py`` so demos look identical whether they run
# against the emulator or fully offline. We add a few extra items per
# category to make the dashboard feel populated.
_STUB_PURCHASE_DATE: date = date(2025, 1, 15)
_STUB_INVENTORY_TEMPLATE: list[dict[str, Any]] = [
    # Laptops -- mix of Pro / Air tier so the picker rules have signal.
    {"type": "laptop", "serial_number": "LPT-2025-001", "brand": "Apple",
     "model": "MacBook Pro 14 M4 Max 64GB", "notes": "32GB+ RAM"},
    {"type": "laptop", "serial_number": "LPT-2025-002", "brand": "Apple",
     "model": "MacBook Pro 14 M4 32GB", "notes": "32GB+ RAM"},
    {"type": "laptop", "serial_number": "LPT-2025-003", "brand": "Apple",
     "model": "MacBook Air 13 M3 16GB", "notes": "Standard tier"},
    {"type": "laptop", "serial_number": "LPT-2025-004", "brand": "Apple",
     "model": "MacBook Air 13 M3 16GB", "notes": "Standard tier"},
    {"type": "laptop", "serial_number": "LPT-2025-005", "brand": "Dell",
     "model": "XPS 15 9540 32GB", "notes": "32GB+ RAM"},
    {"type": "laptop", "serial_number": "LPT-2025-006", "brand": "Lenovo",
     "model": "ThinkPad X1 Carbon Gen 12 16GB", "notes": ""},
    {"type": "laptop", "serial_number": "LPT-2025-007", "brand": "HP",
     "model": "EliteBook 840 G11 16GB", "notes": ""},
    {"type": "laptop", "serial_number": "LPT-2025-008", "brand": "Dell",
     "model": "XPS 13 9340 16GB", "notes": ""},
    {"type": "laptop", "serial_number": "LPT-2025-009", "brand": "Apple",
     "model": "MacBook Pro 16 M4 Pro 32GB", "notes": "32GB+ RAM"},
    {"type": "laptop", "serial_number": "LPT-2025-010", "brand": "Apple",
     "model": "MacBook Air 15 M3 16GB", "notes": "Standard tier"},
    {"type": "laptop", "serial_number": "LPT-2025-011", "brand": "Lenovo",
     "model": "ThinkPad P1 Gen 7 64GB", "notes": "32GB+ RAM"},
    {"type": "laptop", "serial_number": "LPT-2025-012", "brand": "Apple",
     "model": "MacBook Pro 14 M4 16GB", "notes": ""},
    # Mice
    {"type": "mouse", "serial_number": "MSE-2025-001", "brand": "Logitech",
     "model": "MX Master 3S Wireless", "notes": ""},
    {"type": "mouse", "serial_number": "MSE-2025-002", "brand": "Logitech",
     "model": "MX Master 3S Wireless", "notes": ""},
    {"type": "mouse", "serial_number": "MSE-2025-003", "brand": "Apple",
     "model": "Magic Mouse 2 Wireless", "notes": ""},
    {"type": "mouse", "serial_number": "MSE-2025-004", "brand": "Microsoft",
     "model": "Sculpt Ergonomic Wireless", "notes": ""},
    {"type": "mouse", "serial_number": "MSE-2025-005", "brand": "Logitech",
     "model": "MX Anywhere 3S Wireless", "notes": ""},
    {"type": "mouse", "serial_number": "MSE-2025-006", "brand": "Logitech",
     "model": "M720 Triathlon Wireless", "notes": ""},
    {"type": "mouse", "serial_number": "MSE-2025-007", "brand": "Apple",
     "model": "Magic Mouse 2 Wireless", "notes": ""},
    {"type": "mouse", "serial_number": "MSE-2025-008", "brand": "Logitech",
     "model": "MX Master 3S Wireless", "notes": ""},
    {"type": "mouse", "serial_number": "MSE-2025-009", "brand": "Razer",
     "model": "Pro Click Wired", "notes": ""},
    {"type": "mouse", "serial_number": "MSE-2025-010", "brand": "Logitech",
     "model": "MX Master 3S Wireless", "notes": ""},
    # Keyboards
    {"type": "keyboard", "serial_number": "KBD-2025-001", "brand": "Logitech",
     "model": "MX Keys S Wireless", "notes": ""},
    {"type": "keyboard", "serial_number": "KBD-2025-002", "brand": "Apple",
     "model": "Magic Keyboard Wireless", "notes": ""},
    {"type": "keyboard", "serial_number": "KBD-2025-003", "brand": "Keychron",
     "model": "K2 V2 Wireless", "notes": ""},
    {"type": "keyboard", "serial_number": "KBD-2025-004", "brand": "Logitech",
     "model": "MX Keys S Wireless", "notes": ""},
    {"type": "keyboard", "serial_number": "KBD-2025-005", "brand": "Apple",
     "model": "Magic Keyboard Wireless", "notes": ""},
    {"type": "keyboard", "serial_number": "KBD-2025-006", "brand": "Keychron",
     "model": "Q1 Pro Wireless", "notes": ""},
    {"type": "keyboard", "serial_number": "KBD-2025-007", "brand": "Logitech",
     "model": "MX Keys S Wireless", "notes": ""},
    {"type": "keyboard", "serial_number": "KBD-2025-008", "brand": "Das",
     "model": "Keyboard 4 Professional Wired", "notes": ""},
    # Monitors / headsets / webcams / phones for the optional picks.
    {"type": "monitor", "serial_number": "MON-2025-001", "brand": "Dell",
     "model": "U2723QE 27in 4K", "notes": ""},
    {"type": "monitor", "serial_number": "MON-2025-002", "brand": "LG",
     "model": "27UP850 27in 4K", "notes": ""},
    {"type": "monitor", "serial_number": "MON-2025-003", "brand": "Apple",
     "model": "Studio Display 27in 5K", "notes": ""},
    {"type": "headset", "serial_number": "HST-2025-001", "brand": "Sony",
     "model": "WH-1000XM5 Wireless", "notes": ""},
    {"type": "headset", "serial_number": "HST-2025-002", "brand": "Bose",
     "model": "QuietComfort 45 Wireless", "notes": ""},
    {"type": "headset", "serial_number": "HST-2025-003", "brand": "Apple",
     "model": "AirPods Pro 2 Wireless", "notes": ""},
    {"type": "webcam", "serial_number": "WBC-2025-001", "brand": "Logitech",
     "model": "Brio 4K", "notes": ""},
    {"type": "webcam", "serial_number": "WBC-2025-002", "brand": "Logitech",
     "model": "C920 HD Pro", "notes": ""},
    {"type": "phone", "serial_number": "PHN-2025-001", "brand": "Apple",
     "model": "iPhone 15 Pro", "notes": ""},
    {"type": "phone", "serial_number": "PHN-2025-002", "brand": "Samsung",
     "model": "Galaxy S24", "notes": ""},
]
"""Seed records used to populate the stub inventory on first access."""


# Total stub-mode inventory size = 38 items spread across 7 types.
# Exposed as a module-level constant for the demo "what's loaded?" panel.
STUB_INVENTORY_SIZE: int = len(_STUB_INVENTORY_TEMPLATE)


# Module-level state, guarded by a lock so concurrent assigns from
# different asyncio tasks (or test threads) cannot corrupt the store.
_STUB_LOCK: threading.Lock = threading.Lock()
_STUB_STORE: dict[str, _StubAsset] = {}


def _seed_stub_store() -> None:
    """Populate the stub inventory the first time it is accessed."""

    if _STUB_STORE:
        return
    for index, record in enumerate(_STUB_INVENTORY_TEMPLATE, start=1):
        asset = _StubAsset(
            id=f"stub_{record['type']}_{index:03d}",
            type=record["type"],
            serial_number=record["serial_number"],
            brand=record["brand"],
            model=record["model"],
            purchase_date=_STUB_PURCHASE_DATE,
            status="available",
            notes=record.get("notes", ""),
        )
        _STUB_STORE[asset.id] = asset


def reset_stub_inventory() -> None:
    """Wipe the stub store and reseed it. Intended for tests/demos."""

    with _STUB_LOCK:
        _STUB_STORE.clear()
        _seed_stub_store()


def stub_inventory_size() -> int:
    """Return the total number of items currently in the stub store."""

    with _STUB_LOCK:
        _seed_stub_store()
        return len(_STUB_STORE)


# ---------------------------------------------------------------------------
# Firestore detection
# ---------------------------------------------------------------------------


def _force_stub_via_env() -> bool:
    """Allow tests / the demo to force stub mode irrespective of credentials."""

    return os.getenv("AANYA_ASSETS_FORCE_STUB") == "1"


def _try_get_firestore_db() -> Any | None:
    """Best-effort: return a Firestore client, or ``None`` in stub mode.

    We intentionally swallow every exception (import errors, missing
    credentials, network unreachable) and fall back to the stub store
    so the demo never fails because Firestore is asleep.
    """

    if _force_stub_via_env():
        return None
    try:
        from backend.db.firestore_client import get_db  # local import: optional dep
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("backend.db.firestore_client unavailable (%s); using stub.", exc)
        return None
    try:
        return get_db()
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("Firestore client construction failed (%s); using stub.", exc)
        return None


def _utc_now() -> datetime:
    """Return current UTC datetime (factored out for monkey-patching)."""

    return datetime.now(tz=timezone.utc)


# ---------------------------------------------------------------------------
# Public async API
# ---------------------------------------------------------------------------


async def list_available(asset_type: str, limit: int = 25) -> list[dict[str, Any]]:
    """List assets of ``asset_type`` whose ``status='available'``.

    Args:
        asset_type: Inventory category (e.g. ``"laptop"``).
        limit: Maximum number of records to return.

    Returns:
        A list of plain dicts -- the picker LLM does not need full
        Pydantic objects, and dicts serialise straight into the prompt.
    """

    db = _try_get_firestore_db()
    if db is None:
        return await asyncio.to_thread(_stub_list_available, asset_type, limit)
    return await asyncio.to_thread(_firestore_list_available, db, asset_type, limit)


async def atomic_assign(asset_id: str, candidate_id: str) -> dict[str, Any]:
    """Transactionally claim ``asset_id`` for ``candidate_id``.

    The Firestore path uses a transaction: read the doc, verify it is
    still ``available``, then write the assignment. The stub path takes
    the module-level lock and does the same check. Either way we raise
    :class:`AssetUnavailableError` on a race so the orchestrator can
    pick a different item.

    Args:
        asset_id: Firestore document id.
        candidate_id: Candidate to assign the asset to.

    Returns:
        The post-assignment asset record as a dict.

    Raises:
        AssetNotFoundError: If no document has id ``asset_id``.
        AssetUnavailableError: If the asset is not ``available`` (race).
    """

    db = _try_get_firestore_db()
    if db is None:
        return await asyncio.to_thread(_stub_atomic_assign, asset_id, candidate_id)
    return await asyncio.to_thread(_firestore_atomic_assign, db, asset_id, candidate_id)


async def get_inventory_summary() -> dict[str, dict[str, int]]:
    """Return per-type stock counts for the live dashboard.

    Returns:
        Mapping of ``asset_type -> {available, assigned, total}`` for
        every type defined in :data:`AssetTypeLiteral`. Categories with
        no inventory are still present (zeroed) so the frontend can
        render every dashboard card without conditional rendering.
    """

    db = _try_get_firestore_db()
    if db is None:
        return await asyncio.to_thread(_stub_inventory_summary)
    return await asyncio.to_thread(_firestore_inventory_summary, db)


async def get_inventory_available_by_type() -> dict[str, int]:
    """Return ``{type: available_count}`` -- the slim summary the agent embeds."""

    summary = await get_inventory_summary()
    return {asset_type: counts.get("available", 0) for asset_type, counts in summary.items()}


# ---------------------------------------------------------------------------
# Stub-mode implementations
# ---------------------------------------------------------------------------


def _stub_list_available(asset_type: str, limit: int) -> list[dict[str, Any]]:
    """Stub: filter the in-memory store for available items of one type."""

    with _STUB_LOCK:
        _seed_stub_store()
        items = [
            asset.to_public()
            for asset in _STUB_STORE.values()
            if asset.type == asset_type and asset.status == "available"
        ]
    return items[:limit]


def _stub_atomic_assign(asset_id: str, candidate_id: str) -> dict[str, Any]:
    """Stub: locked check-and-set against the in-memory store."""

    with _STUB_LOCK:
        _seed_stub_store()
        asset = _STUB_STORE.get(asset_id)
        if asset is None:
            raise AssetNotFoundError(f"Asset {asset_id!r} not found in stub inventory.")
        if asset.status != "available":
            raise AssetUnavailableError(
                f"Asset {asset_id!r} is {asset.status!r}, not 'available'.",
            )
        asset.status = "assigned"
        asset.assigned_to_candidate_id = candidate_id
        asset.assigned_at = _utc_now()
        return asset.to_public()


def _stub_inventory_summary() -> dict[str, dict[str, int]]:
    """Stub: scan the in-memory store and tally per-type counts."""

    summary: dict[str, dict[str, int]] = {
        asset_type: {"total": 0, "available": 0, "assigned": 0}
        for asset_type in get_args(AssetTypeLiteral)
    }
    with _STUB_LOCK:
        _seed_stub_store()
        for asset in _STUB_STORE.values():
            bucket = summary.setdefault(
                asset.type, {"total": 0, "available": 0, "assigned": 0}
            )
            bucket["total"] += 1
            bucket[asset.status] = bucket.get(asset.status, 0) + 1
    return summary


# ---------------------------------------------------------------------------
# Firestore implementations
# ---------------------------------------------------------------------------


def _firestore_list_available(
    db: Any, asset_type: str, limit: int
) -> list[dict[str, Any]]:
    """Firestore: equality-filter the ``assets`` collection."""

    query = (
        db.collection("assets")
        .where("type", "==", asset_type)
        .where("status", "==", "available")
        .limit(limit)
    )
    results: list[dict[str, Any]] = []
    for snap in query.stream():
        data = snap.to_dict() or {}
        data["id"] = snap.id
        results.append(data)
    return results


def _firestore_atomic_assign(
    db: Any, asset_id: str, candidate_id: str
) -> dict[str, Any]:
    """Firestore: transactional claim of one asset.

    Implementation notes:
      - We use ``db.transaction()`` so the read+write pair is atomic
        from the SDK's perspective.
      - The transaction body is sync because the Firestore Python SDK
        does not expose an async ``Transaction`` class; the outer
        :func:`atomic_assign` wraps this in :func:`asyncio.to_thread`.
    """

    from google.cloud import firestore  # local import: optional dep

    asset_ref = db.collection("assets").document(asset_id)

    @firestore.transactional
    def _txn(transaction: Any) -> dict[str, Any]:
        snap = asset_ref.get(transaction=transaction)
        if not snap.exists:
            raise AssetNotFoundError(f"Asset {asset_id!r} not found in Firestore.")
        data = snap.to_dict() or {}
        if data.get("status") != "available":
            raise AssetUnavailableError(
                f"Asset {asset_id!r} is {data.get('status')!r}, not 'available'.",
            )
        now = _utc_now()
        update = {
            "status": "assigned",
            "assigned_to_candidate_id": candidate_id,
            "assigned_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }
        transaction.update(asset_ref, update)
        merged = {**data, **update, "id": asset_id}
        return merged

    transaction = db.transaction()
    return _txn(transaction)


def _firestore_inventory_summary(db: Any) -> dict[str, dict[str, int]]:
    """Firestore: full-collection scan + Python-side tally."""

    summary: dict[str, dict[str, int]] = {
        asset_type: {"total": 0, "available": 0, "assigned": 0}
        for asset_type in get_args(AssetTypeLiteral)
    }
    for snap in db.collection("assets").stream():
        data = snap.to_dict() or {}
        asset_type = data.get("type", "unknown")
        status = data.get("status", "unknown")
        bucket = summary.setdefault(
            asset_type, {"total": 0, "available": 0, "assigned": 0}
        )
        bucket["total"] += 1
        bucket[status] = bucket.get(status, 0) + 1
    return summary


__all__: list[str] = [
    "AssetNotFoundError",
    "AssetUnavailableError",
    "STUB_INVENTORY_SIZE",
    "atomic_assign",
    "get_inventory_available_by_type",
    "get_inventory_summary",
    "list_available",
    "reset_stub_inventory",
    "stub_inventory_size",
]
