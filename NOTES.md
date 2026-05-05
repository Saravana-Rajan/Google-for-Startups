# Google for Startups AI Agents Challenge — Working Notes

Scratchpad for shared links, references, decisions, and idea direction. See `CLAUDE.md` for fixed project rules.

---

## Hackathon snapshot
- **Track:** Track 1 — Build (Net-New Agents)
- **Submission deadline:** 2026-06-05 5:00 PM PT (≈ Jun 06, 2026 05:30 IST)
- **Today:** 2026-05-05 → ~32 days to deadline, 2 days to challenge kickoff
- **Mandatory tech:** Gemini + ADK + Cloud Run/GKE + MCP for tool access

Full brief: see `docs/01-hackathon/`.

---

## Links shared (master list, with where the content lives once extracted)

| # | URL | Type | Saved to |
|---|-----|------|----------|
| 1 | `services.google.com/fh/files/misc/ai_agents_challenge_designed_guide.pdf` | PDF | `docs/01-hackathon/design-guide.md` *(pending)* |
| 2 | `github.com/google/adk-python` | Repo | README → `docs/04-resources/adk-python.md`; clone → `references/adk-python/` *(pending approval)* |
| 3 | `github.com/google/agents-cli` | Repo | README → `docs/04-resources/agents-cli.md`; clone → `references/agents-cli/` *(pending approval)* |
| 4 | `github.com/Sri-Krishna-V/awesome-adk-agents` | Repo | README → `docs/04-resources/awesome-adk-agents.md` *(pending)* |
| 5 | `github.com/GoogleCloudPlatform/generative-ai/tree/main/search` | Repo subtree | `docs/04-resources/generative-ai-search.md` *(pending)* |
| 6 | `docs.cloud.google.com/gemini-enterprise-agent-platform/scale` | Doc | `docs/03-google-cloud/gemini-enterprise-scale.md` *(pending)* |
| 7 | `docs.cloud.google.com/vertex-ai/generative-ai/docs/grounding/grounding-with-google-search` | Doc | `docs/03-google-cloud/grounding-with-google-search.md` *(pending)* |
| 8 | `devpost.team/google-cloud-for-startups/hackathons/3197?register=true` | Devpost (auth) | Screenshot saved → `docs/01-hackathon/images/devpost-overview.jpeg`, content extracted → `docs/01-hackathon/overview.md` etc. ✅ |
| 9 | `devpost.team/.../3197/additional_details#track-1` | Devpost (auth) | Screenshot saved → `docs/01-hackathon/images/devpost-additional-details.jpeg`, content extracted → `docs/01-hackathon/additional-details.md` ✅ |
| 10 | `s3.amazonaws.com/devpost-public/.../Google%20for%20Startups%20AI%20Agents%20Challenge%20Rules.pdf` | PDF | `docs/01-hackathon/official-rules.md` *(pending)* |
| 11 | `adk.dev/` | Doc landing | `docs/02-adk/README.md` *(pending)* |
| 12 | `adk.dev/get-started/` | Doc | `docs/02-adk/get-started/` *(pending — Python/TS/Go/Java sub-pages)* |
| 13 | (text — mandatory technologies) | Text | `docs/01-hackathon/mandatory-technologies.md` ✅ |

## ADK doc subpages to extract (from user list)

- **Get Started** → Python, TypeScript, Go, Java
- **Build your Agent** → Multi-tool agent · Agent team · Streaming agent · Visual Builder · Coding with AI · Advanced setup
- **Agents** → LLM agents · Workflow agents · Custom agents · Multi-agent systems · Agent routing · Agent Config
- **Models for Agents** → Gemini · Gemma · Claude · Agent Platform hosted · Apigee AI Gateway · Model routing · Ollama · vLLM · LiteLLM · LiteRT-LM
- **Tools and Integrations** → Custom Tools · Function tools · MCP tools · OpenAPI tools · Authentication · Tool limitations
- **Skills for Agents**

---

## Reference repos status

| Repo | Cloned? | Notes |
|------|---------|-------|
| `google/adk-python` | ⏳ pending approval | Official ADK Python source — primary reference |
| `google/agents-cli` | ⏳ pending approval | CLI tooling around ADK |
| `Sri-Krishna-V/awesome-adk-agents` | ⏳ pending approval | Curated list of example ADK agents |
| `GoogleCloudPlatform/generative-ai` (search subtree) | ⏳ pending approval | Vertex AI Search examples |

> User must confirm before clone. Repos go to `references/`.

---

## Project ideas / direction

_TBD — to be filled in after we review reference repos and skim ADK examples. See `docs/01-hackathon/projects-on-devpost.md` for what other teams are already building (avoid crowded categories: hiring, finance-for-solo-founders, dev productivity, education, healthcare)._

---

## Decisions log

- **2026-05-05** — Locked in **Track 1: Build (Net-New Agents)**. Captured full hackathon brief from Devpost screenshots; remaining URLs being fetched in parallel by sub-agents. Folder structure agreed: `docs/` numbered subfolders + `references/` (cloned repos) + `project/` (our build).
