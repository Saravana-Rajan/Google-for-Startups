"""Integration tests for the HireJays FastAPI surface.

Strategy:

* The Firestore client is replaced with an in-memory fake that mimics
  the small subset of the SDK we actually use (``collection``,
  ``document``, ``add``, ``set``, ``get``, ``stream``, ``where``).
* Agent calls are stubbed via ``app.dependency_overrides`` so no live
  Gemini / Judge0 / SendGrid traffic is generated during CI.
* Each test exercises a happy path + at least one error edge (404 or
  422) per router.
"""

from __future__ import annotations

import io
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.api import agent_runners as real_runners
from backend.api.dependencies import (
    get_agent_runners,
    get_application_repo,
    get_asset_repo,
    get_candidate_repo,
    get_cheat_flag_repo,
    get_firestore_client,
    get_generated_test_repo,
    get_job_repo,
    get_refined_jd_repo,
    get_round_repo,
    get_storage_bucket,
)
from backend.db.repositories import (
    ApplicationRepository,
    AssetRepository,
    CandidateRepository,
    CheatFlagRepository,
    GeneratedTestRepository,
    JobRepository,
    RefinedJDRepository,
    RoundRepository,
)
from backend.main import create_app

# ---------------------------------------------------------------------------
# In-memory Firestore fake
# ---------------------------------------------------------------------------


class _FakeSnapshot:
    """Minimal shim mirroring ``firestore.DocumentSnapshot``."""

    def __init__(self, doc_id: str, data: dict[str, Any] | None) -> None:
        self.id = doc_id
        self._data = data
        self.exists = data is not None

    def to_dict(self) -> dict[str, Any] | None:
        return None if self._data is None else dict(self._data)


class _FakeDocumentRef:
    """Document reference that talks to the in-memory store."""

    def __init__(self, store: dict[str, dict[str, Any]], doc_id: str) -> None:
        self._store = store
        self.id = doc_id

    def get(self) -> _FakeSnapshot:
        return _FakeSnapshot(self.id, self._store.get(self.id))

    def set(self, data: dict[str, Any]) -> None:
        self._store[self.id] = dict(data)

    def update(self, data: dict[str, Any]) -> None:
        existing = self._store.setdefault(self.id, {})
        existing.update(data)

    def delete(self) -> None:
        self._store.pop(self.id, None)


class _FakeQuery:
    """Tiny query builder matching the bits of the SDK we exercise."""

    def __init__(self, snapshots: list[_FakeSnapshot]) -> None:
        self._snapshots = snapshots

    def where(self, field: str, op: str, value: Any) -> "_FakeQuery":
        if op != "==":  # pragma: no cover - we only use equality in routers
            raise NotImplementedError(op)
        filtered = [s for s in self._snapshots if (s.to_dict() or {}).get(field) == value]
        return _FakeQuery(filtered)

    def limit(self, n: int) -> "_FakeQuery":
        return _FakeQuery(self._snapshots[:n])

    def stream(self):  # noqa: ANN201 - imitates the SDK signature
        yield from self._snapshots


class _FakeCollection:
    """Collection reference backed by a dict of doc_id -> data."""

    def __init__(self, store: dict[str, dict[str, Any]]) -> None:
        self._store = store

    def document(self, doc_id: str | None = None) -> _FakeDocumentRef:
        return _FakeDocumentRef(self._store, doc_id or uuid.uuid4().hex)

    def add(self, payload: dict[str, Any]) -> tuple[Any, _FakeDocumentRef]:
        doc_id = uuid.uuid4().hex
        self._store[doc_id] = dict(payload)
        return None, _FakeDocumentRef(self._store, doc_id)

    # Query surface -----------------------------------------------------

    def where(self, field: str, op: str, value: Any) -> _FakeQuery:
        return self._snapshots_query().where(field, op, value)

    def limit(self, n: int) -> _FakeQuery:
        return self._snapshots_query().limit(n)

    def stream(self):  # noqa: ANN201 - imitates the SDK signature
        yield from self._snapshots_query().stream()

    def _snapshots_query(self) -> _FakeQuery:
        return _FakeQuery(
            [_FakeSnapshot(doc_id, data) for doc_id, data in self._store.items()]
        )


class FakeFirestore:
    """Drop-in stand-in for ``google.cloud.firestore.Client``."""

    def __init__(self) -> None:
        self._collections: dict[str, dict[str, dict[str, Any]]] = {}

    def collection(self, name: str) -> _FakeCollection:
        return _FakeCollection(self._collections.setdefault(name, {}))


# ---------------------------------------------------------------------------
# Stub agent runner namespace
# ---------------------------------------------------------------------------


class _StubRunners:
    """Captured stub for the ``agent_runners`` module."""

    def __init__(self) -> None:
        self.scheduled_calls: list[str] = []

    async def refine_jd(self, brief: dict[str, Any]) -> dict[str, Any]:
        return real_runners._stub_refined_jd(brief)

    async def run_sourcer(self, refined_jd: dict[str, Any]) -> list[dict[str, Any]]:
        return real_runners._stub_sourcer(refined_jd)

    async def score_resume_pdf(
        self, pdf: bytes, refined_jd: dict[str, Any]
    ) -> dict[str, Any]:
        return real_runners._stub_resume_score()

    async def generate_mcq_test(
        self,
        refined_jd: dict[str, Any],
        *,
        job_id: str,
        num_questions: int = 30,
        time_limit_minutes: int = 30,
    ) -> dict[str, Any]:
        return real_runners._stub_mcq_test(job_id, num_questions, time_limit_minutes)

    def grade_mcq(
        self, test: dict[str, Any], response: dict[str, Any]
    ) -> dict[str, Any]:
        return real_runners._stub_mcq_result(test, response)

    async def generate_coding_test(
        self,
        refined_jd: dict[str, Any],
        *,
        job_id: str,
        num_problems: int = 2,
    ) -> dict[str, Any]:
        return real_runners._stub_coding_test(refined_jd, job_id, num_problems)

    async def grade_coding_submission(
        self, test: dict[str, Any], submissions: list[dict[str, Any]]
    ) -> dict[str, Any]:
        return real_runners._stub_coding_result(test, submissions)

    async def aggregate_cheat_flags(
        self,
        round_id: str,
        candidate_id: str,
        events: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return await real_runners.aggregate_cheat_flags(round_id, candidate_id, events)

    async def analyze_webcam_frame(self, frame_b64: str) -> dict[str, Any]:
        return await real_runners.analyze_webcam_frame(frame_b64)

    async def notify_candidate(self, context: dict[str, Any]) -> dict[str, Any]:
        self.scheduled_calls.append(context.get("decision", ""))
        return {
            "sent": True,
            "provider_message_id": "stub",
            "provider_status": "STUB_MODE",
            "sent_at": datetime.now(tz=timezone.utc).isoformat(),
            "error_message": None,
        }

    async def schedule_interview(self, request: dict[str, Any]) -> dict[str, Any]:
        return {
            "scheduled_at": datetime.now(tz=timezone.utc).isoformat(),
            "calendar_event_id": "evt-stub",
            "meeting_url": "https://meet.example.com/stub",
            "interviewer_email": request.get("interviewer_email") or "i@a.dev",
        }


# ---------------------------------------------------------------------------
# Test fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def fake_db() -> FakeFirestore:
    """Return a fresh in-memory Firestore stand-in for one test."""

    return FakeFirestore()


@pytest.fixture()
def stub_runners() -> _StubRunners:
    """Return a captured stub of the agent-runner namespace."""

    return _StubRunners()


@pytest.fixture()
def client(fake_db: FakeFirestore, stub_runners: _StubRunners) -> TestClient:
    """Return a ``TestClient`` with all dependencies overridden."""

    app = create_app()
    app.dependency_overrides[get_firestore_client] = lambda: fake_db
    app.dependency_overrides[get_storage_bucket] = lambda: None
    app.dependency_overrides[get_agent_runners] = lambda: stub_runners
    app.dependency_overrides[get_job_repo] = lambda: JobRepository(fake_db)
    app.dependency_overrides[get_refined_jd_repo] = (
        lambda: RefinedJDRepository(fake_db)
    )
    app.dependency_overrides[get_candidate_repo] = (
        lambda: CandidateRepository(fake_db)
    )
    app.dependency_overrides[get_application_repo] = (
        lambda: ApplicationRepository(fake_db)
    )
    app.dependency_overrides[get_round_repo] = lambda: RoundRepository(fake_db)
    app.dependency_overrides[get_asset_repo] = lambda: AssetRepository(fake_db)
    app.dependency_overrides[get_cheat_flag_repo] = (
        lambda: CheatFlagRepository(fake_db)
    )
    app.dependency_overrides[get_generated_test_repo] = (
        lambda: GeneratedTestRepository(fake_db)
    )
    return TestClient(app)


def _intake_payload(**overrides: Any) -> dict[str, Any]:
    """Return a sane default ``JobIntakeRequest`` body."""

    payload = {
        "title": "Senior Python Engineer",
        "role": "Build the HireJays backend.",
        "experience_years_min": 3,
        "experience_years_max": 6,
        "location": "Bangalore",
        "employment_type": "full_time",
        "salary_min_lpa": 25.0,
        "salary_max_lpa": 45.0,
        "required_skills": ["Python", "FastAPI"],
        "preferred_skills": ["GCP"],
        "description": "Server-side platform work.",
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------------
# /health
# ---------------------------------------------------------------------------


def test_health_endpoint_returns_version(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"]
    assert "firestore" in body


# ---------------------------------------------------------------------------
# /api/jobs
# ---------------------------------------------------------------------------


def test_create_and_fetch_job_round_trip(client: TestClient) -> None:
    intake = client.post("/api/jobs/", json=_intake_payload())
    assert intake.status_code == 201, intake.text
    body = intake.json()
    assert body["job_id"]
    assert body["refined_jd_id"]
    assert body["status"] == "open"

    detail = client.get(f"/api/jobs/{body['job_id']}")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["job"]["title"] == "Senior Python Engineer"
    assert detail_body["refined_jd"] is not None

    listed = client.get("/api/jobs/")
    assert listed.status_code == 200
    assert any(j["id"] == body["job_id"] for j in listed.json())


def test_create_job_rejects_inverted_salary_range(client: TestClient) -> None:
    bad = client.post(
        "/api/jobs/",
        json=_intake_payload(salary_min_lpa=50.0, salary_max_lpa=10.0),
    )
    assert bad.status_code == 422


def test_get_job_returns_404_when_missing(client: TestClient) -> None:
    response = client.get("/api/jobs/missing-id")
    assert response.status_code == 404


def test_update_job_status(client: TestClient) -> None:
    created = client.post("/api/jobs/", json=_intake_payload()).json()
    response = client.put(
        f"/api/jobs/{created['job_id']}/status",
        json={"status": "paused"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "paused"


# ---------------------------------------------------------------------------
# /api/candidates
# ---------------------------------------------------------------------------


def _seed_candidate(client: TestClient, fake_db: FakeFirestore) -> str:
    """Insert a candidate directly via the repo and return its id."""

    repo = CandidateRepository(fake_db)
    from backend.db.schema import Candidate

    return repo.create(
        Candidate(
            name="Asha Rao",
            email=f"asha+{uuid.uuid4().hex[:6]}@example.com",
            source="direct",
            skills=["Python"],
            experience_years=4.0,
        )
    )


def test_list_and_get_candidate(client: TestClient, fake_db: FakeFirestore) -> None:
    candidate_id = _seed_candidate(client, fake_db)
    listed = client.get("/api/candidates/")
    assert listed.status_code == 200
    assert any(c["id"] == candidate_id for c in listed.json())

    detail = client.get(f"/api/candidates/{candidate_id}")
    assert detail.status_code == 200
    assert detail.json()["candidate"]["id"] == candidate_id


def test_get_candidate_404(client: TestClient) -> None:
    assert client.get("/api/candidates/none-id").status_code == 404


def test_score_resume_404_when_no_application(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    candidate_id = _seed_candidate(client, fake_db)
    response = client.post(f"/api/candidates/{candidate_id}/score-resume")
    assert response.status_code == 404


def test_upload_resume_returns_gs_uri(client: TestClient) -> None:
    files = {
        "file": ("resume.pdf", io.BytesIO(b"%PDF-1.4 stub"), "application/pdf"),
    }
    response = client.post("/api/candidates/upload-resume", files=files)
    assert response.status_code == 201
    body = response.json()
    assert body["gs_uri"].startswith("gs://hiring-platform-475109/resumes/")
    assert body["file_name"] == "resume.pdf"


def test_upload_resume_rejects_wrong_mime(client: TestClient) -> None:
    files = {"file": ("resume.txt", io.BytesIO(b"not a pdf"), "text/plain")}
    response = client.post("/api/candidates/upload-resume", files=files)
    assert response.status_code == 415


# ---------------------------------------------------------------------------
# /api/applications
# ---------------------------------------------------------------------------


def _create_job(client: TestClient) -> dict[str, Any]:
    return client.post("/api/jobs/", json=_intake_payload()).json()


def test_application_create_list_get_advance(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    job = _create_job(client)
    candidate_id = _seed_candidate(client, fake_db)

    create = client.post(
        "/api/applications/",
        json={"job_id": job["job_id"], "candidate_id": candidate_id},
    )
    assert create.status_code == 201, create.text
    application_id = create.json()["id"]

    listed = client.get("/api/applications/")
    assert listed.status_code == 200
    assert any(a["id"] == application_id for a in listed.json())

    detail = client.get(f"/api/applications/{application_id}")
    assert detail.status_code == 200
    assert detail.json()["application"]["id"] == application_id

    advance = client.put(f"/api/applications/{application_id}/advance")
    assert advance.status_code == 200
    body = advance.json()
    assert body["new_round"] == 1
    assert body["new_status"] == "mcq_pending"


def test_application_create_404_for_missing_candidate(client: TestClient) -> None:
    job = _create_job(client)
    response = client.post(
        "/api/applications/",
        json={"job_id": job["job_id"], "candidate_id": "missing"},
    )
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# /api/rounds
# ---------------------------------------------------------------------------


def _create_application(client: TestClient, fake_db: FakeFirestore) -> dict[str, str]:
    job = _create_job(client)
    candidate_id = _seed_candidate(client, fake_db)
    application = client.post(
        "/api/applications/",
        json={"job_id": job["job_id"], "candidate_id": candidate_id},
    ).json()
    return {
        "application_id": application["id"],
        "candidate_id": candidate_id,
        "job_id": job["job_id"],
    }


def test_mcq_generate_fetch_submit_round_trip(
    client: TestClient, fake_db: FakeFirestore, stub_runners: _StubRunners
) -> None:
    ctx = _create_application(client, fake_db)
    generate = client.post(
        f"/api/rounds/{ctx['application_id']}/generate-mcq",
        json={"num_questions": 5, "time_limit_minutes": 10},
    )
    assert generate.status_code == 201, generate.text
    round_id = generate.json()["round_id"]

    candidate_view = client.get(f"/api/rounds/{round_id}/test")
    assert candidate_view.status_code == 200
    test = candidate_view.json()["test"]
    # No correct answers should leak to the candidate.
    for question in test["questions"]:
        assert "correct_answer_index" not in question
        assert "explanation" not in question

    answers = {q["id"]: 0 for q in test["questions"]}
    submission = {
        "candidate_id": ctx["candidate_id"],
        "answers": answers,
        "started_at": datetime.now(tz=timezone.utc).isoformat(),
        "submitted_at": (
            datetime.now(tz=timezone.utc) + timedelta(minutes=2)
        ).isoformat(),
        "time_spent_seconds": 120,
    }
    submit = client.post(f"/api/rounds/{round_id}/submit-mcq", json=submission)
    assert submit.status_code == 200, submit.text
    body = submit.json()
    assert "score" in body["result"]


def test_get_test_for_unknown_round_falls_back_to_demo(client: TestClient) -> None:
    """Unknown round ids degrade to demo content for the demo-mode UX.

    The endpoint used to 404 here, but the frontend now renders a "demo
    mode" test when it follows a stale link, so the contract is "always
    return *some* test even if the round isn't in the DB".
    """

    response = client.get("/api/rounds/missing/test")
    assert response.status_code == 200
    body = response.json()
    assert body["round_id"] == "missing"
    assert body["type"] == "mcq"
    assert body["test"]["questions"]


def test_coding_round_generate_and_submit(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    ctx = _create_application(client, fake_db)
    generate = client.post(
        f"/api/rounds/{ctx['application_id']}/generate-coding",
        json={"num_problems": 1},
    )
    assert generate.status_code == 201, generate.text
    round_id = generate.json()["round_id"]

    candidate_view = client.get(f"/api/rounds/{round_id}/test")
    assert candidate_view.status_code == 200
    problems = candidate_view.json()["test"]["problems"]
    assert problems

    submission = {
        "candidate_id": ctx["candidate_id"],
        "submissions": [
            {
                "problem_id": problems[0]["id"],
                "language": "python",
                "code": "print(input())",
            }
        ],
        "submitted_at": datetime.now(tz=timezone.utc).isoformat(),
    }
    submit = client.post(f"/api/rounds/{round_id}/submit-coding", json=submission)
    assert submit.status_code == 200, submit.text
    assert "result" in submit.json()


def test_post_cheat_events_persists_and_aggregates(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    ctx = _create_application(client, fake_db)
    generate = client.post(
        f"/api/rounds/{ctx['application_id']}/generate-mcq",
        json={"num_questions": 5, "time_limit_minutes": 10},
    )
    round_id = generate.json()["round_id"]

    response = client.post(
        f"/api/rounds/{round_id}/cheat-events",
        json={
            "events": [
                {
                    "type": "tab_switch",
                    "timestamp": datetime.now(tz=timezone.utc).isoformat(),
                    "candidate_id": ctx["candidate_id"],
                    "details": {"hidden_ms": 4500},
                }
            ],
            "aggregate": True,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["persisted"] == 1
    assert body["aggregate"]["total_events"] == 1


def test_cheat_frame_endpoint_returns_analysis(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    ctx = _create_application(client, fake_db)
    generate = client.post(
        f"/api/rounds/{ctx['application_id']}/generate-mcq",
        json={"num_questions": 3, "time_limit_minutes": 5},
    )
    round_id = generate.json()["round_id"]

    response = client.post(
        f"/api/rounds/{round_id}/cheat-frame",
        json={"frame_b64": "AAAA", "candidate_id": ctx["candidate_id"]},
    )
    assert response.status_code == 200
    assert "analysis" in response.json()


def test_schedule_interview_persists_round(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    ctx = _create_application(client, fake_db)
    response = client.post(
        f"/api/rounds/{ctx['application_id']}/schedule-interview",
        json={
            "round_type": "tech1",
            "candidate_id": ctx["candidate_id"],
            "candidate_email": "candidate@example.com",
            "interviewer_email": "interviewer@example.com",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["meeting_url"]
    assert body["round_id"]


# ---------------------------------------------------------------------------
# /api/assets
# ---------------------------------------------------------------------------


def _seed_asset(fake_db: FakeFirestore) -> str:
    """Insert an asset via the repo and return its id."""

    from datetime import date

    from backend.db.schema import Asset

    repo = AssetRepository(fake_db)
    return repo.create(
        Asset(
            type="laptop",
            serial_number=f"SN-{uuid.uuid4().hex[:6]}",
            brand="Dell",
            model="Latitude 5430",
            purchase_date=date(2024, 1, 15),
            status="available",
        )
    )


def test_assets_list_and_summary(client: TestClient, fake_db: FakeFirestore) -> None:
    asset_id = _seed_asset(fake_db)
    listed = client.get("/api/assets/")
    assert listed.status_code == 200
    assert any(a["id"] == asset_id for a in listed.json())

    summary = client.get("/api/assets/summary")
    assert summary.status_code == 200
    body = summary.json()
    assert body["total"] >= 1
    laptop_group = next(g for g in body["by_type"] if g["type"] == "laptop")
    assert laptop_group["available"] >= 1


def test_assets_assign_atomic(client: TestClient, fake_db: FakeFirestore) -> None:
    asset_id = _seed_asset(fake_db)
    candidate_id = _seed_candidate(client, fake_db)

    response = client.post(
        "/api/assets/assign",
        json={"asset_ids": [asset_id], "candidate_id": candidate_id},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["candidate_id"] == candidate_id
    assert body["assets"][0]["status"] == "assigned"


def test_assets_assign_404_when_candidate_missing(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    asset_id = _seed_asset(fake_db)
    response = client.post(
        "/api/assets/assign",
        json={"asset_ids": [asset_id], "candidate_id": "missing"},
    )
    assert response.status_code == 404


def test_assets_assign_409_when_asset_unavailable(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    asset_id = _seed_asset(fake_db)
    candidate_id = _seed_candidate(client, fake_db)
    AssetRepository(fake_db).update(asset_id, {"status": "in_repair"})

    response = client.post(
        "/api/assets/assign",
        json={"asset_ids": [asset_id], "candidate_id": candidate_id},
    )
    assert response.status_code == 409
