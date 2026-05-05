# Sri-Krishna-V/awesome-adk-agents — Curated List

> **Source:** `https://github.com/Sri-Krishna-V/awesome-adk-agents`
> **Fetched:** 2026-05-05
> **Local clone:** `references/awesome-adk-agents/` (shallow, depth=1)

A community-curated list of 80+ production-ready ADK agents, hackathon winners, official Google samples, and learning resources. **Mine this list for example patterns and to avoid building something already in crowded categories.**

## Stats (per README)

- 15.6K stars on the ADK framework itself
- 293 stars on this curated list
- 476 hackathon submissions ($50K prize pool — prior hackathon, not ours)
- 2.8K dependent projects using ADK
- 202 contributors to ADK core

## Featured projects (maintainer's showcase)

| Agent | Category | Description |
|---|---|---|
| Job Interview Agent | HR/Recruitment | AI interview assistant with calendar integration |
| Education Path Advisor for India | Education | Personalized guidance for Indian students |
| Academic Research Assistant | Research | Multi-agent literature review system |
| Project Manager Agent | Productivity | Automated task tracking and monitoring |

## ADK Hackathon Winners (prior hackathon — useful as a quality bar)

**Grand Prize ($15,000):**
- **TradeSage AI** — Multi-agent financial analysis platform using ADK + Vertex AI

**Regional Winners ($8,000 each):**
- **Energy Agent AI** (NA) — Energy customer management
- **Bleach** (EMEA) — Visual AI agent builder via plain English
- **Edu.AI** (APAC) — Educational system democratizing Brazil's education
- **SalesShortcut** (LATAM) — AI-powered SDR

**Honorable Mentions:**
Particle Physics Agent (NL → Feynman diagrams), GreenOps (cost + emissions), Nexora-AI (personalized education), Lucilla (AI game studio), GuardianOS (blockchain compliance), AgriFlow Nexus (farm-to-market), DA-Forge (autonomous developer), Let's ON:DRIVE (drowsy driving prevention), Vendo AI (analytics co-pilot).

> **Pattern:** Multi-agent systems for vertical domains (finance, energy, education, sales, agriculture, dev productivity) won. Single-agent toys did not. **Lesson for Track 1: pick a vertical, build 3–5 collaborating agents, frame a clear B2B narrative.**

## Templates & Starters

- **GoogleCloudPlatform/agent-starter-pack** — Production templates with deploy infra
- **Deep Search ADK Quickstart** — Fullstack research agent (React frontend + HITL)
- **google-adk-test-automation** — Testing framework with CSV reporting
- **linebot-adk** — LINE Bot template (Docker + Cloud Run)
- **google-adk-nextjs-starter** — Next.js integration
- **google-adk-nocode** — No-code visual agent creation

## Community Excellence — Multi-Agent Systems

- rickbot-adk — multi-personality (FastAPI, Next.js, OAuth)
- Forkcast — collaborative dining decisions
- agentic-trading — multi-agent trading w/ risk management
- CRM Data Q&A Agent — RAG over Salesforce
- nyc-monitor — urban intelligence for NYC events
- iam-bobs-brain — enterprise orchestrator (R0–R4 risk tiers)
- adk-web-multi-agent — multi-agent + PostgreSQL

## Community Excellence — Integration & Advanced Patterns

- A2A_ADK_MCP — multi-agent w/ A2A + MCP (**directly relevant — MCP is mandatory for Track 1**)
- Voice-Enabled-Agent — STT + Google Calendar
- mcp-agent-tool-adapter — MCP tools → ADK agents
- Mongoose Migration Agent System — DB migration automation
- adk-agui-middleware — AG-UI protocol bridge via SSE
- agent-os — Kernel-level governance (OWASP Agentic Top 10)
- idun-agent-platform — Production governance (AG-UI, OTel, MCP, SSO, RBAC)

## Community Excellence — Agent Development Platforms

- AgentFlux — Interactive playgrounds + graph visualization
- mate — Production orchestration (50+ LLM providers, persistent memory)
- adk-extra-services — S3, Redis, MongoDB, Azure, Supabase backends
- adk-with-memorybank — Vertex AI Memory Bank integration

## Community Excellence — Domain-Specific

Financial: zerodha-mcp, tradesage-mvp, Financial_ADK_Agent_Graph_Database (Neo4j)
Travel: Google-Agent-Development-Kit-Demo (travel planner)
Data viz: google-adk-data-visualization-agent
Healthcare: Medical_Search_Pro_Agent
Generic framework: Cognisphere
Content: YouTube-Thumbnail-Agent
Customer support: production-ai-customer-support
Trends: AI Trends Analysis Pipeline (Exa/Tavily/Firecrawl)
Recruiting: Job Finder Agent (Mistral OCR), JobSearch-Agent (LinkedIn/Indeed/Glassdoor), adk_hiring_agent
Email: Email ADK Agent
Local-LLM: MCP-Gemma-3-Agent (Ollama + MCP YouTube)
DevOps: sre-bot
Research: Research-Assistant-Agent (ArXiv + Flask + Vertex AI)
Books: Ai-Agents-EditorHouse (automated book creation)
Messaging: WhatsApp-agent (WhatsApp + MCP)

## Learning Resources

### Featured platform
**Google ADK Training Hub** — 35+ hands-on tutorials, production deploy patterns, multi-agent architectures, Cloud Run/Vertex AI deploy, React/Next.js integration.

### Quickstart courses
- ADK Crash Course by Brandon Hancock (YouTube)
- A2A Crash Course by Brandon Hancock (YouTube)
- adk-made-simple
- google-adk-demos
- google-adk-masterclass (20 modules)
- Fast-LLM-Agent-MCP — LLMs + RAG + agents + MCP
- how-to-build-ai-agent

### Official hands-on
- Google ADK Codelabs
- Build Your First ADK Agent Workforce (3-part)
- Building GraphRAG Agents with ADK and Neo4j (65-min codelab)
- 5-Day Agents Course on Kaggle
- Introduction to Agents Whitepaper

### Tutorials & walkthroughs
- adk-mcp-a2a-crash-course (Notion/ElevenLabs, YouTube)
- MongoDB-ADK-Agents (official grocery agent w/ Vector Search)
- datascale (multi-agent doc builder)
- adk-walkthrough
- RAG-Agent-Tutorial (Vertex AI, YouTube)
- MCP Integration Tutorial (local + remote MCP, YouTube)
- google-adk-visual-agent-builder-demo
- build-with-adk (design patterns + production architectures)

#### From `awesome-llm-apps` — Google ADK Tutorial Examples

**Structured Output:** Customer Support Ticket Agent · Email Generator Agent
**Tool-Using:** Code Execution · Google Search · Filesystem · LangChain integration · CrewAI integration
**Callback:** Lifecycle · LLM interaction · Tool execution
**Plugin:** Plugin-based agent
**Multi-Agent Patterns:** Sequential · Loop · Parallel
**Multi-Agent Apps:** AI Financial Coach · AI Home Renovation · AI SEO Audit Team · Multimodal UI/UX Feedback

### Articles & best practices
- *Introducing the File Search Tool in Gemini API* — managed RAG w/ free storage
- *More Ways to Build, Scale, and Govern AI Agents w/ Vertex AI Agent Builder*
- ***ADK Architecture: When to Use Sub-Agents versus Agents as Tools*** ← critical for our design decisions
- *From Zero to Multi-Agents: A Beginner's Guide to Google ADK*
- *Ralph Loop with Google ADK: AI Agents That Verify, Not Guess*
- ***Choosing the Right Deployment Path for Your Google ADK Agents*** ← Cloud Run vs Vertex AI vs GKE
- *Announcing a Datastore-Backed Session Service for the ADK*
- *Drawing Charts in Your AI Agent Frontend with Google ADK*
- *Build a Python AI Agent in 15 Minutes with Google ADK and MongoDB Atlas Vector Search*
- *Building Next-Gen AI Agents with Google ADK, MCP, RAG and Ollama*
- *Google ADK + LM Studio: Local agent development*
- *Building a Knowledge Base from Your Codebase using Google ADK*
- *Optimize Your Google ADK Agent's SOP with GEPA*

### Video
- Introducing Agent Development Kit (ADK) — 3-min product overview
- Getting started with ADK — 12-min hello-world
- Google Launches an Agent SDK – ADK Deep Dive — independent review
- Agent Factory: Recap — BigQuery Data Engineering and Data Science agents
- ADK Tutorial Playlist

## Official Google Examples (use as reference, not production-ready as-is)

### Research & Analysis
Academic Research Agent · Data Science Agent (NL→SQL) · FOMC Research Agent · LLM Auditor (chatbot fact-check w/ Search) · YouTube Analyst (Plotly viz)

### Business & Customer Service
Auto Insurance Agent (Apigee) · Brand Search Optimization · Brand Aligner · Customer Service Agent · Financial Advisor (educational) · Incident Management (ServiceNow) · Order Processing (HITL)

### E-commerce & Marketing
Personalized Shopping · Marketing Agency · Travel Concierge · Google Trends · Product Catalog Ad Generation

### Development & Technical
Software Bug Assistant (RAG) · Machine Learning Engineering (autonomous ML) · RAG Systems (Vertex AI RAG Engine + citations) · Data Engineering Agent (BigQuery + Dataform) · Plumber Data Engineering Assistant (Spark/Beam/dBT) · SWE Benchmark · Tau2 Benchmark

### Specialized
Image Scoring · CAMEL Integration · Deep Search (fullstack research, React) · Medical Pre-Authorization · Short Movie Agents · Podcast Transcript · Blog Writer · Story Teller · Safety Guardrail Plugins · Antom Payment · Realtime Conversational · ADK Bidi-streaming Demo · AI Security Agent (red team) · Currency Agent · Hierarchical Workflow Automation · Parallel Task Decomposition · Policy-as-Code · Retail AI Location Strategy

### Other languages
**TypeScript:** Customer Service Agent
**Java:** Software Bug Assistant · Time Series Forecasting
**Go:** LLM Auditor · Boat Agent · Naval List · Sail Researcher

## Quick start (from README)

```bash
# Install ADK
pip install google-adk

# Create your first agent
adk create my-agent
cd my-agent

# Run with web UI
adk web
```

## Repo metadata

- License: Apache-2.0
- Languages: Python 89.8% · JS 5.1% · HTML 4.8% · Dockerfile 0.3%

## Notes for our Track 1 build — what we'll mine from this list

1. **Avoid crowded verticals** that already have multiple entries: hiring/recruiting, finance for individuals, dev productivity, content generation, education for students.
2. **Strong patterns to study:**
   - `A2A_ADK_MCP` — A2A + MCP combined (matches Track 1 + Track 3 themes)
   - `iam-bobs-brain` — risk-tiered enterprise orchestrator
   - `agent-os` / `idun-agent-platform` — production governance models (good for Business Case score)
   - `tradesage-mvp` and `Financial_ADK_Agent_Graph_Database` — graph-DB-backed reasoning
3. **Read first:** the *"When to Use Sub-Agents versus Agents as Tools"* article — settles a key design question.
4. **Read second:** the *"Choosing the Right Deployment Path"* article — Cloud Run vs Vertex AI Agent Engine vs GKE picks.
