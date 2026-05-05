# backend/

FastAPI application that fronts the HireJays agents. It exposes REST endpoints for the
Next.js frontend, talks to Firestore for state, Cloud Storage for artifacts (resumes,
recordings, offer PDFs), and routes incoming requests to the coordinator agent (or to
specialist agents directly when appropriate). The container built from the repo
`Dockerfile` runs `uvicorn backend.main:app` on port 8080 in Cloud Run. Shared
utilities (auth, settings loader, GCP clients, logging) live alongside the routers
in this package.
