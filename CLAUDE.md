# CLAUDE.md — Google for Startups AI Agents Challenge

This file is loaded automatically every Claude session in this directory. Keep it small and high-signal.

## What this project is
We are building **HireJays** — a fully autonomous AI hiring & onboarding platform — for the **Google for Startups AI Agents Challenge** (Devpost hackathon, deadline **2026-06-05 5:00 PM PT**). Track choice: **Track 1 — Build (Net-New Agents)**.

**Pitch:** *HireJays is your fully autonomous AI hiring team — from sourcing on LinkedIn/Naukri to onboarding on Day 1 — powered by 15 collaborating agents on Google Cloud.*

**Full spec:** `PROJECT_SPEC.md` (architecture, agent list, demo storyboard, build plan).

## GCP project (locked)
- **Project ID:** `gemini-enterprise-475109`
- **Display name:** `Gemini Enterprise`
- **Credit code + secrets:** `secrets.local.md` (gitignored — never commit)

## Avatar personas
- **Arjun** — Tech Interviewer 1 (sharp, technical, fundamentals)
- **Vikram** — Tech Interviewer 2 (analytical, system design)
- **Ananya** — HR Round + Salary Negotiator (warm, professional, closes deals)

## Mandatory technologies (non-negotiable per the rules)
- **Intelligence:** Gemini API, *or* third-party LLM deployed via Agent Platform.
- **Orchestration:** Agent Development Kit (ADK), *or* LangChain / CrewAI managed on Agent Platform.
- **Infrastructure:** Google Cloud — Cloud Run or GKE.
- **Track 1 specific:** use **Model Context Protocol (MCP)** to securely connect to external tools.
- **Strongly recommended:** Multi-agent design + Grounding (Vertex AI Search / Google Search / Google Maps / private data) + RAG.

> Single-agent toy projects will not score well. Judges weight **Business Case (30%)** equal to **Technical Implementation (30%)**. A compelling B2B/business narrative matters as much as the code.

## Folder layout
```
docs/
├── 01-hackathon/        Devpost rules, schedule, criteria, examples (PDFs extracted here too)
│   └── images/          Screenshots and figures
├── 02-adk/              All ADK docs (adk.dev) — the orchestration framework we'll use
│   ├── get-started/     Language quickstarts: Python, TS, Go, Java
│   ├── build-your-agent/  Multi-tool, agent team, streaming, visual builder, etc.
│   ├── agents/          LLM, workflow, custom, multi-agent systems, routing, config
│   ├── models/          Gemini, Gemma, Claude, hosted, Apigee, routing, Ollama, vLLM, LiteLLM, LiteRT-LM
│   ├── tools-and-integrations/  Custom, function, MCP, OpenAPI, auth, limits, skills
│   └── images/
├── 03-google-cloud/     Gemini Enterprise scale, Vertex AI grounding, etc.
└── 04-resources/        awesome-adk-agents, generative-ai/search, repo READMEs
references/              Cloned reference repos (read-only — don't edit)
project/                 Our actual hackathon submission code lives here
NOTES.md                 Working scratchpad: links shared, decisions log, idea direction
```

## Key links (full list and notes in `NOTES.md`)
- **Hackathon:** `https://devpost.team/google-cloud-for-startups/hackathons/3197`
- **ADK docs:** `https://adk.dev/` and `https://adk.dev/get-started/`
- **ADK Python source:** `https://github.com/google/adk-python`
- **Agents CLI:** `https://github.com/google/agents-cli`
- **Awesome ADK Agents:** `https://github.com/Sri-Krishna-V/awesome-adk-agents`
- **Devpost rules PDF:** `https://s3.amazonaws.com/devpost-public/Google/DfT/Google%20for%20Startups%20AI%20Agents%20Challenge%20Rules.pdf`
- **Designed guide PDF:** `https://services.google.com/fh/files/misc/ai_agents_challenge_designed_guide.pdf`

## Deployment & secrets policy (user directive — DO NOT VIOLATE)

- **No Secret Manager.** User explicitly does NOT want Google Secret Manager used.
- **Env vars set via Cloud Build.** Use `cloudbuild.yaml` with `--set-env-vars` flag on `gcloud run deploy` to inject secrets at deploy time. Sensitive values are read from Cloud Build substitution variables (e.g. `_HEYGEN_API_KEY`) which are configured in the Cloud Build trigger UI.
- **Local dev:** read from `.env` file (gitignored). Use `python-dotenv`.
- **Never** add `google-cloud-secret-manager` to `pyproject.toml`. Never write code that calls Secret Manager APIs.

## Conventions
- **Markdown files:** kebab-case filenames; one topic per file; preserve original headings from source where possible.
- **Quotes:** when copying official wording from Devpost / Google docs, wrap in blockquotes and cite the URL.
- **Don't fabricate API details.** If unsure of an ADK API, fetch the doc page rather than guessing.
- **Reference repos** in `references/` are read-only mirrors — don't modify; they exist for reading and grepping.
- **Our code** goes in `project/` — that folder is where the actual submission gets built.

## How to work in this repo
- New session: read this file + `PROJECT_SPEC.md` + `NOTES.md` for current state.
- When the user shares a new link, fetch it and either (a) save under the right `docs/` subfolder if it's reference material, or (b) note it in `NOTES.md` if it's just a pointer.
- Project direction is locked — see `PROJECT_SPEC.md`. Begin writing project code in `project/`.

## ⚡ ALWAYS use parallel sub-agents to save time (user directive)

The user has permanently instructed: **default to dispatching multiple sub-agents in parallel for any non-trivial task.** Do not work serially when the work can be split. Do not wait for the user to ask for parallelism every time.

**When to dispatch parallel agents (do this proactively):**
- Building or scaffolding multiple files / modules / agents — one sub-agent per file/module
- Fetching multiple URLs / docs — one sub-agent per source (or batch parallel WebFetch calls in one message)
- Writing tests for multiple components — one sub-agent per component
- Refactoring across multiple files — split by file
- Researching independent questions — one sub-agent per question
- Setting up infrastructure (Cloud Run + Firestore + storage + secrets etc.) — one sub-agent per resource
- Building the 15 HireJays agents — dispatch in batches of 4-5 parallel sub-agents per group

**Rules:**
- Always send multiple Agent tool calls in a SINGLE message (so they actually run concurrently)
- Foreground when I need their output before next step; background when truly independent
- Each sub-agent prompt must be self-contained (it doesn't see this conversation)
- Track all parallel work via TaskCreate / TaskUpdate so the user sees progress

**Don't be timid about parallelism.** The user has Claude Code Max ($200 plan) — capability is not the constraint. Speed and finishing on time are. Default to 3-5 parallel agents whenever the work permits.
