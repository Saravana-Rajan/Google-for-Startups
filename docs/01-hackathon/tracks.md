# Tracks

The challenge has three tracks. **We are doing Track 1.**

---

## Track 1 — Build (Net-New Agents) ← OUR TRACK

> Start with a blank canvas and a complex business problem. In this track, you will leverage the Agent Development Kit (ADK) — or your preferred open-source framework like LangChain or CrewAI — to architect a net-new autonomous agent. Your goal is to move from **static code to declarative intent**. Show us how your agent can use the **Model Context Protocol (MCP)** to securely connect to external tools, gather context, and execute tasks autonomously.

**Key requirements implied:**
- Net-new agent (no pre-existing system)
- Use ADK (preferred) or LangChain / CrewAI on the Agent Platform
- Move from static code → declarative intent
- Use MCP to securely connect to external tools
- Demonstrate autonomous task execution (not just chat)

### Worked example from Devpost (Smart Facility Energy Agent)
> The startup uses the Agent Development Kit (ADK) to build the core orchestration engine. The agent utilizes the Model Context Protocol (MCP) to securely connect to the building's existing IoT HVAC sensors and real-time local weather APIs. Instead of just reporting data, the agent moves from static code to declarative intent. It autonomously lowers heating in unoccupied conference rooms based on scheduled calendar data.

---

## Track 2 — Optimize (Existing Agents)

> Got an agent that works in a sandbox but struggles with the edge cases of the real world? This track is about treating AI quality as a rigorous engineering discipline. Bring your existing experimental agent and use our new optimization tools. You'll stress-test multi-step reasoning, debug stalled logic, and programmatically refine your system instructions to achieve production-grade reliability and enterprise scale.

Tools mentioned: **Agent Simulation**, **Agent Observability**, **Agent Optimizer**.

---

## Track 3 — Refactor for Google Cloud Marketplace & Gemini Enterprise

> Got an existing agent that is ready for prime time? This track is dedicated to taking your current, functional agents and refactoring their architecture to meet the requirements of the Google Cloud ecosystem. This is your opportunity to transform an MVP into a scalable, monetizable asset prepped for listing on the Google Cloud Marketplace and within Gemini Enterprise.

### Track 3 architectural mandates
- **B2B Focus** — agent's core function must solve a clear B2B challenge.
- **Cloud-Native Runtime** — runtime must migrate natively to Google Cloud (GKE or Cloud Run).
- **Google Cloud Powered Intelligence** — reasoning engine must be running on Gemini, or a third-party LLM deployed exclusively through Agent Platform.
- **A2A Interoperability** — communication layer must use the Agent-to-Agent (A2A) protocol so the agent can be discovered by and coordinate with other enterprise agents.
