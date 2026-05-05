"""Unit tests for the Asset Assigner agent.

Every test runs in stub mode (``AANYA_ASSETS_FORCE_STUB=1``) so there
are zero live Firestore round-trips. The single live-Firestore
integration test is skipped unless real credentials are wired in.
"""

from __future__ import annotations

import os
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from pydantic import ValidationError

from agents.asset_assigner import (
    AssetAssignment,
    AssetAssignmentResult,
    AssetNotFoundError,
    AssetPickReason,
    AssetRequest,
    AssetUnavailableError,
    STUB_INVENTORY_SIZE,
    assign_assets,
    atomic_assign,
    get_inventory_summary,
    list_available,
    reset_stub_inventory,
    stub_inventory_size,
)
from agents.asset_assigner import agent as agent_module


# ---------------------------------------------------------------------------
# Test fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _force_stub_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pin every test to the in-memory inventory."""

    monkeypatch.setenv("AANYA_ASSETS_FORCE_STUB", "1")
    reset_stub_inventory()


@pytest.fixture
def sample_request() -> AssetRequest:
    """A canonical happy-path request used by several tests."""

    return AssetRequest(
        candidate_id="cand_001",
        candidate_name="Asha Reddy",
        candidate_email="asha@example.com",
        role_title="Senior Backend Engineer",
        seniority="senior",
        location="Bengaluru, India",
    )


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------


def test_asset_request_default_requested_assets() -> None:
    """Default ``requested_assets`` should be the standard Day-1 trio."""

    req = AssetRequest(
        candidate_id="c1",
        candidate_name="Test User",
        candidate_email="test@example.com",
        role_title="Software Engineer",
        seniority="mid",
        location="Bengaluru",
    )
    assert req.requested_assets == ["laptop", "mouse", "keyboard"]


def test_asset_request_rejects_invalid_seniority() -> None:
    """``seniority`` must be one of the canonical buckets."""

    with pytest.raises(ValidationError):
        AssetRequest(
            candidate_id="c1",
            candidate_name="Test User",
            candidate_email="test@example.com",
            role_title="Software Engineer",
            seniority="wizard",  # type: ignore[arg-type]
            location="Bengaluru",
        )


def test_asset_request_rejects_invalid_email() -> None:
    """``candidate_email`` must validate as an email address."""

    with pytest.raises(ValidationError):
        AssetRequest(
            candidate_id="c1",
            candidate_name="Test User",
            candidate_email="not-an-email",
            role_title="Software Engineer",
            seniority="mid",
            location="Bengaluru",
        )


def test_asset_request_rejects_unknown_asset_type() -> None:
    """``requested_assets`` must only contain known asset types."""

    with pytest.raises(ValidationError):
        AssetRequest(
            candidate_id="c1",
            candidate_name="Test User",
            candidate_email="test@example.com",
            role_title="Software Engineer",
            seniority="mid",
            location="Bengaluru",
            requested_assets=["spaceship"],  # type: ignore[list-item]
        )


def test_asset_pick_reason_round_trip() -> None:
    """``AssetPickReason`` round-trips through JSON cleanly."""

    raw = '{"asset_id": "stub_laptop_001", "reasoning": "newest"}'
    pick = AssetPickReason.model_validate_json(raw)
    assert pick.asset_id == "stub_laptop_001"
    assert pick.reasoning == "newest"


def test_asset_assignment_result_defaults() -> None:
    """Defaulted fields stay empty when omitted."""

    result = AssetAssignmentResult(
        request_id="req_001",
        candidate_id="cand_001",
        successful=True,
    )
    assert result.assignments == []
    assert result.failed_types == []
    assert result.inventory_after == {}
    assert result.notification_sent is False
    assert result.error_message is None


# ---------------------------------------------------------------------------
# Inventory tests (stub mode)
# ---------------------------------------------------------------------------


def test_stub_inventory_size_constant_matches_template() -> None:
    """``STUB_INVENTORY_SIZE`` should match the live store on first read."""

    assert STUB_INVENTORY_SIZE == stub_inventory_size()
    assert STUB_INVENTORY_SIZE >= 30  # demo floor


@pytest.mark.asyncio
async def test_list_available_returns_only_matching_type() -> None:
    """``list_available`` filters to one asset type at a time."""

    laptops = await list_available("laptop")
    assert laptops, "stub store should ship with laptops"
    assert all(item["type"] == "laptop" for item in laptops)
    assert all(item["status"] == "available" for item in laptops)


@pytest.mark.asyncio
async def test_atomic_assign_decrements_available_count() -> None:
    """A successful assign must subtract one from the type's available count."""

    before = await get_inventory_summary()
    laptops = await list_available("laptop")
    chosen = laptops[0]

    record = await atomic_assign(chosen["id"], "cand_xyz")
    assert record["status"] == "assigned"
    assert record["assigned_to_candidate_id"] == "cand_xyz"

    after = await get_inventory_summary()
    assert after["laptop"]["available"] == before["laptop"]["available"] - 1
    assert after["laptop"]["assigned"] == before["laptop"]["assigned"] + 1
    # Total count is invariant under assignment.
    assert after["laptop"]["total"] == before["laptop"]["total"]


@pytest.mark.asyncio
async def test_atomic_assign_is_idempotent_against_double_claim() -> None:
    """Re-assigning an already-assigned asset must raise ``AssetUnavailableError``."""

    laptops = await list_available("laptop")
    chosen = laptops[0]

    await atomic_assign(chosen["id"], "cand_first")
    with pytest.raises(AssetUnavailableError):
        await atomic_assign(chosen["id"], "cand_second")


@pytest.mark.asyncio
async def test_atomic_assign_unknown_id_raises_not_found() -> None:
    """A missing asset id must raise ``AssetNotFoundError``."""

    with pytest.raises(AssetNotFoundError):
        await atomic_assign("does_not_exist", "cand_xyz")


@pytest.mark.asyncio
async def test_get_inventory_summary_covers_all_types() -> None:
    """Summary must report every literal type even if its count is zero."""

    summary = await get_inventory_summary()
    for asset_type in (
        "laptop", "mouse", "keyboard", "monitor", "headset", "webcam", "phone",
    ):
        assert asset_type in summary
        assert {"total", "available", "assigned"}.issubset(summary[asset_type].keys())


# ---------------------------------------------------------------------------
# Picker tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_fallback_picker_prefers_high_spec_for_senior(
    sample_request: AssetRequest,
) -> None:
    """The deterministic fallback picker should pick a Pro-tier laptop for seniors."""

    candidates = await list_available("laptop")
    pick = agent_module._fallback_pick(candidates, sample_request, "laptop")
    chosen = next(c for c in candidates if c["id"] == pick.asset_id)
    assert agent_module._is_high_spec(chosen["model"]), (
        f"expected a high-spec model for senior, got {chosen['model']}"
    )


@pytest.mark.asyncio
async def test_fallback_picker_prefers_high_ram_for_ml_role() -> None:
    """ML role + laptop should bias the picker toward 32GB+ RAM models."""

    req = AssetRequest(
        candidate_id="cand_ml",
        candidate_name="ML Eng",
        candidate_email="ml@example.com",
        role_title="Senior ML Engineer",
        seniority="senior",
        location="Bengaluru",
    )
    candidates = await list_available("laptop")
    pick = agent_module._fallback_pick(candidates, req, "laptop")
    chosen = next(c for c in candidates if c["id"] == pick.asset_id)
    assert agent_module._is_high_ram(chosen["model"], chosen.get("notes", "")), (
        f"expected a 32GB+ RAM laptop for ML role, got {chosen['model']}"
    )


@pytest.mark.asyncio
async def test_fallback_picker_prefers_wireless_peripheral(
    sample_request: AssetRequest,
) -> None:
    """Mouse / keyboard pool should narrow to wireless models when present."""

    candidates = await list_available("mouse")
    pick = agent_module._fallback_pick(candidates, sample_request, "mouse")
    chosen = next(c for c in candidates if c["id"] == pick.asset_id)
    assert agent_module._is_wireless(chosen["model"]), (
        f"expected wireless mouse, got {chosen['model']}"
    )


# ---------------------------------------------------------------------------
# assign_assets() happy path
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_assign_assets_happy_path_assigns_all_three_types(
    monkeypatch: pytest.MonkeyPatch,
    sample_request: AssetRequest,
) -> None:
    """All three default asset types should be assigned with stock decremented."""

    # Force the deterministic picker so this test never touches the LLM,
    # even if google-adk is installed.
    monkeypatch.setattr(agent_module, "picker_agent", None)

    # Capture pre-assignment counts.
    before = await get_inventory_summary()

    # Stub the notifier so we don't try to send real email.
    notifier_mock = AsyncMock(return_value=True)
    monkeypatch.setattr(agent_module, "_trigger_notification", notifier_mock)

    result = await assign_assets(sample_request)

    assert result.successful is True
    assert len(result.assignments) == 3
    types_assigned = {a.asset_type for a in result.assignments}
    assert types_assigned == {"laptop", "mouse", "keyboard"}
    assert result.failed_types == []
    assert result.error_message is None
    assert result.notification_sent is True

    # Inventory snapshot in the response should reflect the assigns.
    for t in ("laptop", "mouse", "keyboard"):
        assert result.inventory_after[t] == before[t]["available"] - 1


@pytest.mark.asyncio
async def test_assign_assets_fires_notifier_with_assignments(
    monkeypatch: pytest.MonkeyPatch,
    sample_request: AssetRequest,
) -> None:
    """The notifier hook must receive the request + assignments list."""

    monkeypatch.setattr(agent_module, "picker_agent", None)
    notifier_mock = AsyncMock(return_value=True)
    monkeypatch.setattr(agent_module, "_trigger_notification", notifier_mock)

    await assign_assets(sample_request)

    notifier_mock.assert_awaited_once()
    call_args = notifier_mock.await_args
    assert call_args is not None
    passed_req, passed_assignments = call_args.args
    assert passed_req is sample_request
    assert len(passed_assignments) == 3
    assert all(isinstance(a, AssetAssignment) for a in passed_assignments)


# ---------------------------------------------------------------------------
# assign_assets() failure paths
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_assign_assets_marks_out_of_stock_types_as_failed(
    monkeypatch: pytest.MonkeyPatch,
    sample_request: AssetRequest,
) -> None:
    """When laptops are exhausted the request should report failed_types=['laptop']."""

    monkeypatch.setattr(agent_module, "picker_agent", None)
    monkeypatch.setattr(
        agent_module, "_trigger_notification", AsyncMock(return_value=True)
    )

    # Drain the laptop pool so the next request finds none.
    laptops = await list_available("laptop", limit=1000)
    for laptop in laptops:
        await atomic_assign(laptop["id"], "cand_drain")

    result = await assign_assets(sample_request)

    assert result.successful is False
    assert result.failed_types == ["laptop"]
    types_assigned = {a.asset_type for a in result.assignments}
    assert types_assigned == {"mouse", "keyboard"}
    assert result.inventory_after["laptop"] == 0


@pytest.mark.asyncio
async def test_assign_assets_skipped_notifier_when_no_assignments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If nothing was assigned the notifier should not be called."""

    monkeypatch.setattr(agent_module, "picker_agent", None)
    notifier_mock = AsyncMock(return_value=True)
    monkeypatch.setattr(agent_module, "_trigger_notification", notifier_mock)

    # Drain *every* type the request needs.
    for asset_type in ("laptop", "mouse", "keyboard"):
        items = await list_available(asset_type, limit=1000)
        for item in items:
            await atomic_assign(item["id"], "cand_drain")

    req = AssetRequest(
        candidate_id="cand_late",
        candidate_name="Late Joiner",
        candidate_email="late@example.com",
        role_title="Backend Engineer",
        seniority="mid",
        location="Bengaluru",
    )
    result = await assign_assets(req)

    assert result.assignments == []
    assert set(result.failed_types) == {"laptop", "mouse", "keyboard"}
    assert result.notification_sent is False
    notifier_mock.assert_not_awaited()


# ---------------------------------------------------------------------------
# Mocked LLM picker test
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_assign_assets_uses_llm_pick_when_returned(
    monkeypatch: pytest.MonkeyPatch,
    sample_request: AssetRequest,
) -> None:
    """When _llm_pick returns a specific id, that id must end up assigned.

    Mocks ``_llm_pick`` directly (rather than reaching into ADK) so the
    test still runs in fully offline / stub-mode against the in-memory
    inventory.
    """

    monkeypatch.setattr(
        agent_module, "_trigger_notification", AsyncMock(return_value=True)
    )

    laptops_before = await list_available("laptop")
    first_laptop_id = laptops_before[0]["id"]
    last_laptop_id = laptops_before[-1]["id"]
    assert first_laptop_id != last_laptop_id, "need >=2 laptops to differentiate"

    async def _fake_pick(
        candidates: list[dict[str, Any]],
        req: AssetRequest,
        asset_type: str,
    ) -> AssetPickReason:
        # Always pick the *last* item in the pool so we can verify the
        # LLM mock is actually consulted (the deterministic fallback
        # would pick the newest, which is typically near the start).
        return AssetPickReason(
            asset_id=candidates[-1]["id"],
            reasoning=f"mock pick for {asset_type}",
        )

    with patch.object(agent_module, "_llm_pick", side_effect=_fake_pick):
        result = await assign_assets(sample_request)

    laptop_assignment = next(a for a in result.assignments if a.asset_type == "laptop")
    # The assigned laptop must be the last one in the pre-call pool --
    # exactly what the mock picker chose.
    assert laptop_assignment.asset_id == last_laptop_id


# ---------------------------------------------------------------------------
# Live Firestore integration (skipped by default)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not os.getenv("AANYA_RUN_FIRESTORE_INTEGRATION"),
    reason="Set AANYA_RUN_FIRESTORE_INTEGRATION=1 to exercise live Firestore.",
)
@pytest.mark.asyncio
async def test_assign_assets_against_live_firestore(
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # pragma: no cover - exercised only with real credentials
    """Smoke test against a real Firestore instance.

    Disables stub mode and runs one full ``assign_assets`` cycle.
    Requires:
      * ``AANYA_RUN_FIRESTORE_INTEGRATION=1``
      * Valid GCP credentials (``GOOGLE_APPLICATION_CREDENTIALS``).
      * ``GCP_PROJECT_ID`` pointing at a project with the ``assets``
        collection seeded.
    """

    monkeypatch.delenv("AANYA_ASSETS_FORCE_STUB", raising=False)
    req = AssetRequest(
        candidate_id="integration_cand",
        candidate_name="Integration User",
        candidate_email="integration@example.com",
        role_title="Backend Engineer",
        seniority="mid",
        location="Bengaluru",
        requested_assets=["laptop"],
    )
    result = await assign_assets(req)
    assert isinstance(result, AssetAssignmentResult)
    assert result.assignments  # must have assigned at least one laptop


__all__: list[str] = []
