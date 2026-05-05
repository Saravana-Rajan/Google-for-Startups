# google/agents-cli — Reference Repo Notes

> **Source:** `https://github.com/google/agents-cli`
> **Fetched:** 2026-05-05
> **Local clone:** `references/agents-cli/` (shallow, depth=1)

## Tagline

> Turn your favorite coding assistant into an expert at building and deploying agents on Google Cloud.

`agents-cli` is **a tool *for* coding agents, not a coding agent itself**. It gives Claude Code / Gemini CLI / Codex / Antigravity the **skills + commands** to scaffold, evaluate, deploy, and govern ADK agents on Google Cloud — so we don't have to learn every CLI and service ourselves.

## Important links

- PyPI — https://pypi.org/project/google-agents-cli/
- Docs — https://google.github.io/agents-cli/
- Issues — https://github.com/google/agents-cli/issues
- Release Notes — https://github.com/google/agents-cli/blob/main/RELEASE_NOTES.md

## Quick install

**Prerequisites:** Python 3.11+, [uv](https://docs.astral.sh/uv/getting-started/installation/), Node.js.

```bash
# Full install (CLI + skills)
uvx google-agents-cli setup

# Just the skills — coding agent handles the rest
npx skills add google/agents-cli
```

Then open Gemini CLI / Claude Code / Codex and ask it to build something using agents-cli.

## Skills it installs into your coding agent

| Skill | What your coding agent learns |
|-------|---|
| `google-agents-cli-workflow` | Development lifecycle, code preservation rules, model selection |
| `google-agents-cli-adk-code` | ADK Python API — agents, tools, orchestration, callbacks, state |
| `google-agents-cli-scaffold` | Project scaffolding — `create`, `enhance`, `upgrade` |
| `google-agents-cli-eval` | Evaluation methodology — metrics, evalsets, LLM-as-judge, trajectory scoring |
| `google-agents-cli-deploy` | Deployment — Agent Runtime, Cloud Run, GKE, CI/CD, secrets |
| `google-agents-cli-publish` | Gemini Enterprise registration |
| `google-agents-cli-observability` | Cloud Trace, logging, third-party integrations |

> **For us:** these skills, once installed into Claude Code, will give Claude direct knowledge of how to build/deploy our Track 1 agent. Worth doing early.

## CLI command reference

### Quick reference
| Command | What it does |
|---|---|
| `agents-cli setup` | Install CLI + skills to coding agents |
| `agents-cli scaffold <name>` | Create a new agent project |
| `agents-cli eval run` | Run agent evaluations |
| `agents-cli deploy` | Deploy to Google Cloud |
| `agents-cli publish gemini-enterprise` | Register with Gemini Enterprise |

### Authentication
| Command | Description |
|---|---|
| `agents-cli login` | Authenticate with Google Cloud or AI Studio |
| `agents-cli login --status` | Show auth status |

### Scaffold
| Command | Description |
|---|---|
| `agents-cli scaffold <name>` | Create a new agent project |
| `agents-cli scaffold enhance` | Add deployment, CI/CD, or RAG to existing project |
| `agents-cli scaffold upgrade` | Upgrade project to newer agents-cli version |

### Develop
| Command | Description |
|---|---|
| `agents-cli run "prompt"` | Run agent with a single prompt |
| `agents-cli install` | Install project deps |
| `agents-cli lint` | Code quality checks (Ruff) |

### Evaluate
| Command | Description |
|---|---|
| `agents-cli eval run` | Run agent evaluations |
| `agents-cli eval compare` | Compare two eval result files |

### Deploy & Publish
| Command | Description |
|---|---|
| `agents-cli deploy` | Deploy to Google Cloud |
| `agents-cli publish gemini-enterprise` | Register with Gemini Enterprise |
| `agents-cli infra single-project` | Provision single-project infra |
| `agents-cli infra cicd` | Set up CI/CD + staging/prod infra |

### Data
| Command | Description |
|---|---|
| `agents-cli infra datastore` | Provision datastore for RAG |
| `agents-cli data-ingestion` | Run data ingestion pipeline |

### Other
| Command | Description |
|---|---|
| `agents-cli info` | Show project config + CLI version |
| `agents-cli update` | Force reinstall skills to all IDEs |

## Architecture diagram

https://raw.githubusercontent.com/google/agents-cli/main/docs/src/assets/architecture.png

## FAQ highlights

- **Not an alternative to coding agents** — it's a tool *for* them.
- **vs raw `adk`?** ADK is the framework; agents-cli wraps the build→eval→deploy lifecycle on Google Cloud around it.
- **Need Google Cloud?** Local dev (`create`, `run`, `eval`) works with just an [AI Studio API key](https://aistudio.google.com/apikey). Deploy needs GCP.
- **Existing project?** Use `scaffold enhance` to add deploy/CI/CD.
- **Standalone use?** Yes — every command works from terminal directly; skills just make coding agents better at calling them.

## Pre-GA / Terms

- Pre-GA Offering — "as is", limited support.
- Distribution: pre-built `.whl` (not from-source). Code is not obfuscated; can extract `.whl` to inspect.

## Repo top-level layout (from clone)

```
agents-cli/
├── .github/
├── docs/                  # Doc source
├── skills/                # Agent skills packages — read these to understand what gets installed
├── CONTRIBUTING.md
├── LICENSE                # Apache-2.0
├── README.md
└── RELEASE_NOTES.md
```

## Notes for our Track 1 build

- **Strongly consider** running `npx skills add google/agents-cli` early so Claude Code learns the deploy lifecycle.
- The skill `google-agents-cli-deploy` directly maps to the hackathon's Cloud Run / GKE mandate.
- For our project: scaffold with `agents-cli scaffold <name>`, develop locally with AI Studio key, deploy with `agents-cli deploy` once we have a GCP project.
