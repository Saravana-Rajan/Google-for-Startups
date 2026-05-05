# The Complete Resource Guide — AI Agents Challenge 2026

> **Source PDF:** https://services.google.com/fh/files/misc/ai_agents_challenge_designed_guide.pdf
> **Title in PDF:** *Google for Startups — AI Agents Challenge — The complete resource guide — 2026*
> **Pages:** 8
> **Fetched:** 2026-05-05

This is the official Google for Startups participant guide — the curated playbook of *which* tools, repos, and docs to use for each track. It is **not** the legal rules (those are in `official-rules.md`). It IS the most useful single document for figuring out the build path.

---

## Cover & welcome (pages 1–2)

> Welcome to the Google for Startups AI Agents Challenge! This challenge is designed specifically to give startup teams the dedicated support, credits, and technical resources needed to build production-ready agents using **Gemini Enterprise Agent Platform (Agent Platform)**.
>
> All eligible startups who create a project will receive **$500 in credits** and a chance to win a share of a **$90,000 prize pool**.

### Sign up for Google Cloud (page 2)
Existing users: visit `cloud.google.com/` and create a new project.
New users:
1. **Sign in:** Go to `cloud.google.com`, click "Get started for free", log in with your Gmail account.
2. **Initial setup:** Select your country, agree to the Terms of Service, click Continue.
3. **Verify identity:** Select **Individual** as account type. Enter name, address, payment method (required to block bots; you will not be auto-charged), then click Start My Free Trial.
4. **Initiate project:** In Cloud Console, click the project drop-down menu in the top-blue navigation bar and select **New Project**.
5. **Create project:** Enter a project name (e.g., `Startup-AI-Challenge-app`), leave Organization as **No organization**, click Create.

---

## Three specialized tracks (page 3 — Track 1 deep-dive)

> To meet startups where they are — whether you're just starting a project or ready to scale — we have structured the competition around three core tracks.

### Track 1 — Build (Net-new agents)

> For those starting with a blank canvas and a complex business problem. Participants will leverage the **Agent Development Kit (ADK)** — or preferred frameworks like LangChain or CrewAI — to architect autonomous agents that use the **Model Context Protocol (MCP)** to securely connect to external tools.

#### Accessing and bootstrapping agent tools on GCP

> To move fast and avoid building from scratch, use Google's Agent Development Kit (ADK) and community templates to instantly bootstrap your project.

| Resource | What it does | Where |
|---|---|---|
| **Understand the Core ADK Framework** | Review the **code-first toolkit** to understand how Agents, Sessions, and Runners work together. | `https://adk.dev/` |
| **Bootstrap via the Agents CLI** | The fastest path to a working prototype. Use the newly launched **Agents CLI** to instantly scaffold and clone production-ready templates for **ReAct, RAG, and Multi-Agent patterns** right from your terminal. | `https://github.com/google/agents-cli` |
| **Access the Agent Starter Pack repository** | If you prefer manual approach over CLI, use the official **Agent Starter Pack** repository to access foundational code for ReAct, RAG, and Multi-Agent patterns. | (linked from PDF — likely `GoogleCloudPlatform/agent-starter-pack`) |
| **Explore pre-configured examples** | Browse the curated community list of 80+ hackathon-winning and pre-configured agents (customer support, data analytics, structured output) — **Awesome ADK Agents**. | `https://github.com/Sri-Krishna-V/awesome-adk-agents` |
| **Quick setup in Cloud Shell** | You don't need a local environment. Open **Cloud Shell** in your GCP console, run git clone on your chosen template, configure your API keys, and test your agent directly in the browser before deploying. | Cloud Console |

#### Learn how to build agents on google-adk

> To see exactly how developers are building, orchestrating, and deploying agents using Google's ADK, explore the following code repositories and documentation:

- **Official Python ADK repository (`google/adk-python`):** Primary source of truth for the Python framework. Main branch contains essential snippets for setting up the **5-layer architecture**, defining agent logic, utilizing pre-built tools (like the **MCP and OpenAPI specs**), and running the **AgentEngineSandboxCodeExecutor**.
- **Official Agent Platform documentation:** Google Cloud's official quickstarts and code snippets. Bridges the gap between local code and cloud deployment, showing how to connect ADK configurations to a runtime for effortless scaling.
- **ADK Agents community collection:** A massive curated GitHub repository featuring over **80 production-ready agent templates** and hackathon-winning projects. Best place for highly specific functional snippets like "Structured Output Agents" or "Multi-Agent Orchestration."
- **Agent Search and grounding notebooks:** For RAG/Optimization tracks, this official Google Cloud repository provides **Jupyter Notebooks** with snippets on how to securely ground ADK agent responses using **Datastores** and **Google Search**.

---

## Deploying and integrating agents with Agent Platform tools (page 4)

> Once you have bootstrapped your agent code, the next step is deploying it to Google Cloud's managed infrastructure and connecting it to your enterprise data.

The four documentation paths Google explicitly directs you to:

1. **Deploy to Agent Runtime** — Take your local ADK code and deploy it to a fully-managed runtime. Documentation covers scaling, IAM security configuration, and customizing your agent's container image to transition from prototype to production.
2. **Grounding and custom RAG (Agent Search)** — Connect your agent to **Agent Search Data Stores** to prevent hallucinations. Allows you to ground your agent's responses using enterprise data stored natively in **Cloud Storage or BigQuery**.
3. **Managing state (Sessions and Memory Bank)** — A production agent requires contextual memory. The guide details how to configure your **ADK `AdkApp` class** to use **Agent Runtime Sessions** and **Memory Banks** to store individual interactions and retain long-term user preferences.
4. **Public grounding (Google Search)** — For agents requiring real-time public data, use the **"Grounding with Google Search"** tool. Provides API request configurations and explains how to display compliant search suggestions directly to your users.

### Worked example sidebar — Smart Facility Energy Agent (Track 1)

> **The concept:** A Smart Facility Energy Agent — a multi-agent system designed to help commercial property managers dynamically optimize their building's energy consumption based on occupancy, weather forecasts, and grid pricing.
>
> **The build:** Move from a blank canvas to a functional prototype that connects to external tools and executes tasks autonomously. The startup uses **ADK** to build the core orchestration engine. The agent utilizes the **Model Context Protocol (MCP)** to securely connect to the building's existing IoT HVAC sensors and real-time local weather APIs.
>
> **The action:** Instead of just reporting data, the agent moves from static code to declarative intent. It autonomously lowers heating in unoccupied conference rooms based on scheduled calendar data.

---

## Track 2 — Optimize (Existing agents) (page 5)

> Designed for teams with existing agents that need to transition from sandbox experimentation to real-world reliability. This track focuses on **stress-testing multi-step reasoning, debugging stalled logic, and refining system instructions** to achieve production-grade scale.

### Testing and refining your agent

- **Framework flexibility (Mix and match):** Agent Platform services (Simulation, Observability, Runtime, etc.) work with any agent framework. ADK is most seamless, but you can use ADK standalone, without these services, or mix-and-match with **LangChain** or **CrewAI**.
- **The Agents CLI:** Easiest way for a developer to build, evaluate, and iterate on optimizations. Next-generation tool for agent workflows (replacing the previous **agents-starter-pack**).
- **Agent Simulation and Evaluation:** Use the Evaluation and Simulation documentation to learn how to generate **synthetic user interactions** and **multivariable edge cases**. Stress-test your agent against established baselines in a controlled environment.
- **Agent Observability:** Implement observability to **visually trace complex reasoning** and debug decision-making bottlenecks.
- **Managing State (Sessions, Runtime and Memory Bank):** A production agent requires contextual memory. Configure **Agent Runtime Sessions** to maintain context during long, multi-turn evaluations.

### Deploying and submitting your optimized agent

- **Deploy to Agent Runtime** — Scaling and IAM security configuration to ensure deployed agent is robust enough to handle simulated complex scenarios.
- **Grounding (Custom RAG)** — Securely connect to Agent Search Data Stores. Ground responses using real or mock data stored natively in Cloud Storage or BigQuery.
- **Public grounding (Google Search)** — If edge-case testing revealed need for real-time data (like a sudden weather event), use Grounding with Google Search.
- **Capture your demo** — Build a simple frontend (or use the Cloud console UI) to showcase your agent. **Tip for Track 2 submissions: Your demo video should clearly highlight the "before and after."**

#### Worked example — Track 2

> **The concept:** Take an agent that works perfectly in a sandbox and apply rigorous engineering discipline to make it handle real-world edge cases.
>
> **The build:** The team uses **Agent Simulation** to generate synthetic user interactions and test the agent against rare, multivariable events in a controlled environment. By leveraging **Agent Observability**, the startup can visually trace the agent's complex reasoning to debug stalled logic where the agent couldn't decide whether to prioritize occupant comfort or energy cost. They then use **Agent Optimizer** to programmatically refine the system instructions to handle the conflict seamlessly in the future.
>
> **The action:** The Smart Facility Energy Agent works well on a normal day, but struggles when a sudden extreme weather event occurs at the exact same time a utility provider issues a peak-demand pricing surge.

---

## Track 3 — Refactor for Google Cloud Marketplace and Gemini Enterprise (page 6)

> Transform your functional MVP into a scalable, monetizable asset ready for the enterprise market. This track involves migrating runtimes to Google Cloud and refactoring architectures to utilize the **Agent-to-Agent (A2A) protocol** for discovery and coordination within the Google Cloud Agent Marketplace.

> **\*Important Note on Marketplace Listing:** Completing Track 3 ensures your agent meets the **foundational technical criteria** for Gemini Enterprise. However, submission to this challenge **does not guarantee** a listing on the Google Cloud Marketplace. Final publication requires further business and security evaluations, plus formal partnership agreements with Google Cloud.

### Step-by-step

- **Validate your B2B use case** — Agent must be explicitly designed for business workflows. Adjust any consumer-focused messaging, security posture, and application logic to serve an enterprise buyer.
- **Migrate to a Google Cloud Runtime** — Host your application logic and compute on Google Cloud. Use **Cloud Run** for rapidly scaling, stateless, containerized microservices, or **GKE** for complex orchestration and stateful workloads.
- **Route LLMs through Model Garden** — Ensure strict data security by powering your reasoning engine with Gemini or a third-party/open-source LLM deployed specifically through **Model Garden**.
- **Implement the A2A Protocol** — Refactor your architecture to be **A2A-native**. Allows your agent to securely authenticate and exchange data with other agents in a customer's environment.
- **Multi-agent orchestration (Agent Builder overview)** — Use this overview to understand how to securely connect your ADK agent to other enterprise ecosystems using the **Agent2Agent protocol** and **Agent Garden tools**.
- **Finalize documentation** — Provide comprehensive documentation mapping your **GKE/Cloud Run deployment architecture**, detailing your model usage and data processing, and outlining the specific A2A intents your agent exposes and consumes.

#### Build example #1 (Smart Facility Energy Agent — Track 3)

> The startup refactors the agent to run natively on Google Cloud infrastructure, deploying it via **Cloud Run** or **Google Kubernetes Engine (GKE)** to ensure effortless scale. They ensure the underlying reasoning engine is exclusively powered by **Gemini**. To guarantee the agent is secure by design, they implement **Agent Identity** to assign a unique cryptographic ID to the agent. The team implements the **Agent-to-Agent (A2A) protocol**. This allows their Energy Agent to seamlessly communicate with a company's internal HR Agent to anticipate building occupancy spikes during all-hands meetings and pre-cool the building during off-peak hours.

#### Build example #2 (Marketing Agent — Track 3)

> The agent (example: marketing agent) runs natively on Google Cloud infrastructure, utilizing **Cloud Run** or **GKE** to handle the high-compute demands of multi-modal video assembly and ensuring effortless scale. The underlying reasoning and generation engine is powered by **Gemini**, allowing the agent to analyze PDF briefs, generate storyboards, and orchestrate audio-visual assets in a single workflow. The Agent utilizes the **A2A protocol**, allowing the agent to seamlessly communicate with a company's internal **Digital Asset Manager (DAM) Agent** to retrieve approved brand logos and product imagery, ensuring every generated video remains perfectly on-brand and compliant.

---

## Why participate? (page 7-8)

| Benefit | Detail |
|---|---|
| **Cloud credits** | All eligible startups receive **$500 in credits** to fuel their development. |
| **Prize pool** | Compete for a portion of over **$90,000** in total prizes. |
| **Technical support** | Access to Google experts, technical webinars, and dedicated resource guides. |
| **Global recognition** | Showcase your work to a panel of expert judges and the broader Google Cloud ecosystem. |

---

## Operational call-outs for our Track 1 build

What this guide tells us we should do (in order):

1. **Sign up for Google Cloud** with a Gmail; create a new project named something like `Startup-AI-Challenge-app`. (Page 2 walks through it.)
2. **Open Cloud Shell** to skip local dev setup entirely — you can run `git clone`, configure API keys, and test in-browser.
3. **Bootstrap via `agents-cli`** — `uvx google-agents-cli setup` then `agents-cli scaffold <name>` is the fastest path.
   - Alternative: clone the **Agent Starter Pack** repo (manual route).
4. **Mine `awesome-adk-agents`** for the closest matching pre-built pattern (ReAct / RAG / Multi-Agent).
5. **Wire MCP tools** to the agent for any external connections (this is the Track 1 mandate).
6. **For state:** use ADK's `AdkApp` with **Agent Runtime Sessions** + **Memory Bank** — don't roll your own.
7. **For grounding:** Vertex AI Search (private data, in Cloud Storage or BigQuery) + Google Search grounding (public data).
8. **Deploy to Cloud Run** as the simplest production target. GKE only if we need stateful workloads.
9. **Demo video tip:** "before and after" framing was specifically called out for Track 2 — for Track 1, focus on showing the agent **acting**, not just answering.
10. **Architecture diagram is judging input** (Section 8 of rules) — bake one into the submission package.

## What's NOT in this guide that we still need

- The actual URL of the **Agent Starter Pack** repository (PDF mentions but linked text not parseable from the binary). Likely `https://github.com/GoogleCloudPlatform/agent-starter-pack`.
- The actual URL of the **Agent Platform documentation** (probably `https://docs.cloud.google.com/gemini-enterprise-agent-platform/` — that's the parent we already fetched).
- Specifics of **Agent Identity** (cryptographic agent IDs) and **Model Garden** — referenced but no deep links extracted from the PDF binary.
