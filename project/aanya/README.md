# HireJays

HireJays is an autonomous, multi-agent AI hiring and onboarding platform built for the
**Google for Startups AI Agents Challenge (Track 1)**. It takes a hiring manager from
"we have a vacancy" to "the new joiner is fully onboarded on Day 1" with minimal
human intervention.

## What HireJays does

A coordinator orchestrates **14 specialist agents** across the full hiring lifecycle:

1. **coordinator** — orchestrator that routes work between every other agent
2. **jd_refiner** — turns rough requirements into a polished job description
3. **sourcer** — pulls candidates from Naukri (RSS / MCP) and other channels
4. **resume_scorer** — ranks resumes against the JD using Gemini
5. **mcq_test** — generates and grades role-specific MCQ assessments
6. **cheat_detector** — flags suspicious patterns during online tests
7. **coding_test** — runs and grades coding challenges via Judge0
8. **auto_notifier** — sends emails / WhatsApp messages at every stage
9. **scheduler** — books interview slots on Google Calendar
10. **tech_interviewer_1** — first-round AI interviewer (HeyGen avatar)
11. **tech_interviewer_2** — deep-dive technical interviewer
12. **hr_negotiator** — handles compensation conversations
13. **offer_generator** — drafts and routes the offer letter (DocuSign)
14. **asset_assigner** — provisions laptop, accounts, accesses
15. **doc_verifier_day1** — verifies KYC / joining documents on Day 1

The full architectural spec, data flow, and agent contracts live in
[`PROJECT_SPEC.md`](../../PROJECT_SPEC.md) at the repo root.

## Tech stack

- **Agents**: Google ADK (Python 3.11+) with Gemini 2.5 (Flash for dev, Pro for prod) via Vertex AI
- **Backend**: FastAPI on Cloud Run
- **Frontend**: Next.js (App Router)
- **Data**: Firestore (state) + Cloud Storage (artifacts)
- **GCP project**: `gemini-enterprise-475109`
- **Region**: `asia-south1` (Vertex AI in `us-central1`)
- **Bucket**: `hiring-platform-475109`

## Folder layout

```
aanya/
  agents/             # 15 ADK agents (one folder each)
  backend/            # FastAPI app, Firestore/GCS layer, utilities
  frontend/           # Next.js app
  mcp-servers/        # Custom MCP servers (Naukri, asset inventory, ...)
  infra/              # Dockerfile, Cloud Run config, IaC
  data/               # Sample data and fixtures
    fixtures/         # Pytest fixtures and seed data
  tests/              # Pytest test suite
  pyproject.toml      # Python project config
  Dockerfile          # Backend container
  Makefile            # Common commands
  .env.example        # Environment template
```

## Develop locally

```bash
# 1. Create a virtualenv (Python 3.11+) and activate it
python -m venv .venv
. .venv/Scripts/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1

# 2. Install the package and dev tools
make install                      # equivalent to: pip install -e ".[dev]"

# 3. Copy the env template and fill in your keys
cp .env.example .env

# 4. Authenticate to GCP
gcloud auth application-default login
gcloud config set project gemini-enterprise-475109

# 5. Run the API
make dev                          # uvicorn backend.main:app --reload --port 8000

# 6. Run the frontend (separate terminal)
make frontend                     # cd frontend && npm run dev

# 7. Run tests
make test
```

## Deploy

The backend is containerised (see [`Dockerfile`](./Dockerfile)) and deployed to
Cloud Run in `asia-south1`. From the repo root:

```bash
gcloud run deploy aanya-backend \
  --source . \
  --region asia-south1 \
  --project gemini-enterprise-475109 \
  --allow-unauthenticated
```

The frontend is deployed separately (see [`frontend/README.md`](./frontend/README.md)).

## License

Apache License 2.0 — see [`LICENSE`](./LICENSE).
