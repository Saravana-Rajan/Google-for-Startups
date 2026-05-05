"""``/api/assets`` router.

Exposes the inventory dashboard endpoints used by the Asset Assigner UI:
list / filter, summary counts for the dashboard cards, and atomic
assignment of one or more assets to a single candidate.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, get_args

from fastapi import APIRouter, Depends, HTTPException, Query

from backend.api.dependencies import get_asset_repo, get_candidate_repo
from backend.api.models import (
    AssetAssignRequest,
    AssetAssignResponse,
    AssetSummaryGroup,
    AssetSummaryReport,
    AssetSummaryResponse,
)
from backend.db.repositories import AssetRepository, CandidateRepository
from backend.db.schema import Asset, AssetStatus, AssetType

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/assets", tags=["assets"])


def _summary(asset: Asset) -> AssetSummaryResponse:
    """Project an ``Asset`` document into the API list-row model."""

    return AssetSummaryResponse(
        id=asset.id,
        type=asset.type,
        serial_number=asset.serial_number,
        brand=asset.brand,
        model=asset.model,
        status=asset.status,
        assigned_to_candidate_id=asset.assigned_to_candidate_id,
    )


@router.get("/", response_model=list[AssetSummaryResponse])
async def list_assets(
    type: AssetType | None = Query(default=None),
    status: AssetStatus | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    asset_repo: AssetRepository = Depends(get_asset_repo),
) -> list[AssetSummaryResponse]:
    """Return assets filtered by type and/or status."""

    filt: dict[str, Any] = {}
    if type:
        filt["type"] = type
    if status:
        filt["status"] = status
    assets = asset_repo.list(filter=filt or None, limit=limit)
    return [_summary(a) for a in assets]


@router.get("/summary", response_model=AssetSummaryReport)
async def asset_summary(
    asset_repo: AssetRepository = Depends(get_asset_repo),
) -> AssetSummaryReport:
    """Return per-type counts for the inventory dashboard cards."""

    all_assets = asset_repo.list(limit=1000)
    grouped: dict[AssetType, dict[str, int]] = {}
    for asset_type in get_args(AssetType):
        grouped[asset_type] = {
            "total": 0,
            "available": 0,
            "assigned": 0,
            "in_repair": 0,
            "retired": 0,
        }
    for asset in all_assets:
        grouped[asset.type]["total"] += 1
        grouped[asset.type][asset.status] = grouped[asset.type].get(asset.status, 0) + 1
    by_type = [
        AssetSummaryGroup(
            type=t,
            total=counts["total"],
            available=counts.get("available", 0),
            assigned=counts.get("assigned", 0),
            in_repair=counts.get("in_repair", 0),
            retired=counts.get("retired", 0),
        )
        for t, counts in grouped.items()
    ]
    return AssetSummaryReport(by_type=by_type, total=len(all_assets))


@router.post("/assign", response_model=AssetAssignResponse)
async def assign_assets(
    request: AssetAssignRequest,
    asset_repo: AssetRepository = Depends(get_asset_repo),
    candidate_repo: CandidateRepository = Depends(get_candidate_repo),
) -> AssetAssignResponse:
    """Atomically assign one or more assets to a candidate.

    Validates every asset exists and is currently ``available`` before
    issuing any writes. If validation fails for any single asset the
    whole operation is rejected with a 409 — partial assignments would
    leave the inventory in a confusing state.
    """

    if candidate_repo.get_by_id(request.candidate_id) is None:
        raise HTTPException(
            status_code=404, detail=f"Candidate {request.candidate_id} not found."
        )

    assets: list[Asset] = []
    for asset_id in request.asset_ids:
        asset = asset_repo.get_by_id(asset_id)
        if asset is None:
            raise HTTPException(
                status_code=404, detail=f"Asset {asset_id} not found."
            )
        if asset.status != "available":
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Asset {asset_id} is {asset.status!r}, not 'available'."
                ),
            )
        assets.append(asset)

    now_iso = datetime.now(tz=timezone.utc).isoformat()
    updated: list[AssetSummaryResponse] = []
    for asset in assets:
        asset_repo.update(
            asset.id,
            {
                "status": "assigned",
                "assigned_to_candidate_id": request.candidate_id,
                "assigned_at": now_iso,
            },
        )
        refreshed = asset_repo.get_by_id(asset.id)
        if refreshed is not None:
            updated.append(_summary(refreshed))

    return AssetAssignResponse(candidate_id=request.candidate_id, assets=updated)


__all__: list[str] = ["router"]
