# Additional Details (from Devpost "Additional Details" page)

> Source: `https://devpost.team/google-cloud-for-startups/hackathons/3197/additional_details`

## Examples — what kind of system to build

To help visualize the scope, here are example multi-agent systems Devpost suggests:

- **Automated Talent Sourcing Agent** — screens inbound resumes against open roles, uses internal knowledge bases to evaluate candidate experience against company hiring rubrics, and dynamically generates tailored technical interview questions.
- **IT Incident Resolution System** — triages backend alerts, queries historical tickets via RAG, and safely runs diagnostics to propose automated fixes.
- **Dynamic Supply Chain Predictor** — monitors real-world weather events and cross-references them with internal inventory data to proactively alert affected clients.

> **The end goal:** leveraging **Gemini Enterprise Agent Platform** to move beyond simple chatbots and engineer **scalable, production-ready systems that take meaningful action**.

---

## End-to-end example across all three tracks — Smart Facility Energy Agent

**The Concept:** A multi-agent system designed to help commercial property managers dynamically optimize their building's energy consumption based on occupancy, weather forecasts, and grid pricing.

### Track 1 — Build (Net-New Agents)
> Move from a blank canvas to a functional prototype that connects to external tools and executes tasks autonomously.

- **The Build:** Use the Agent Development Kit (ADK) to build the core orchestration engine. The agent uses the **Model Context Protocol (MCP)** to securely connect to the building's existing IoT HVAC sensors and real-time local weather APIs.
- **The Action:** Instead of just reporting data, the agent moves from static code to **declarative intent**. It autonomously lowers heating in unoccupied conference rooms based on scheduled calendar data.

### Track 2 — Optimize (Existing Agents)
- **The Action:** The agent works well on a normal day, but struggles when a sudden extreme weather event occurs at the same time a utility provider issues a peak-demand pricing surge.
- **The Build:** The team uses **Agent Simulation** to generate synthetic user interactions and test the agent against rare, multi-variable events in a controlled environment. By leveraging **Agent Observability**, the startup can visually trace the agent's complex reasoning to debug stalled logic where the agent couldn't decide whether to prioritize occupant comfort or energy cost. They then use **Agent Optimizer** to programmatically refine the system instructions to handle the conflict.

### Track 3 — Refactor (Marketplace & Enterprise Ready)
- **The Build:** Refactor the agent to run natively on Google Cloud infrastructure, deploying it via Cloud Run or Google Kubernetes Engine (GKE) to ensure effortless scale. Reasoning engine is exclusively powered by Gemini. To guarantee security by design, implement **Agent Identity** to assign a unique cryptographic ID to the agent. The team implements the **Agent-to-Agent (A2A) protocol** so the Energy Agent can seamlessly communicate with a company's internal HR Agent to anticipate building occupancy spikes during all-hands meetings and pre-cool the building during off-peak hours.

### Track 3 architectural mandates (recap)
- **B2B Focus** — solve a clear B2B challenge.
- **Cloud-Native Runtime** — migrate runtime to Google Cloud (GKE or Cloud Run).
- **Google Cloud Powered Intelligence** — reasoning engine on Gemini or third-party LLM via Agent Platform.
- **A2A Interoperability** — use Agent-to-Agent protocol for cross-agent coordination.

---

## Key Considerations for Participants
- **Focus on the design and orchestration of interactions between multiple agents** using the Agent Development Kit.
- **Focus on the deployment of your multi-agent system on Agent Engine.**
- **Clearly articulate a compelling business use case** for your multi-agent solution.
- **Strategically employ Grounding** (using Vertex AI Search, Google Search, Google Maps, private data) **and RAG** (with Vertex AI Search or custom implementations) to enhance the knowledge and reliability of individual agents.
- **Clearly demonstrate how the collaboration between agents**, enhanced by effective grounding and retrieval, leads to a more powerful and capable solution than a single agent could achieve.

---

## Resources mentioned on the page
- **ADK** → `https://adk.dev/`
- **The Complete Resource Guide** → (link from Devpost; will be fetched and saved separately)

## Contact
- For additional questions: **dani@devpost.com**
