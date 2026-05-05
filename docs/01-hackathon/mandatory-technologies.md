# Mandatory Technologies

> Your project **must** be built using Google's agent platform, specifically incorporating the three layers below.

| Layer            | Requirement                                                                                                                          |
|------------------|--------------------------------------------------------------------------------------------------------------------------------------|
| **Intelligence** | The **Gemini API** *or* a third-party LLM deployed exclusively through **Agent Platform**.                                          |
| **Orchestration**| The newly launched **Agent Development Kit (ADK)** *or* a supported open-source framework (e.g., **LangChain**, **CrewAI**) managed on the platform. |
| **Infrastructure** | **Google Cloud** deployment (e.g., **Cloud Run** or **GKE**).                                                                     |

## What this means for our Track 1 build
- ✅ **Must use:** Gemini (via Gemini API or Agent Platform), ADK for orchestration, Cloud Run or GKE for deployment.
- ✅ **Should use:** MCP for external tool access (Track 1 explicitly calls this out).
- ✅ **Strongly recommended:** Grounding (Vertex AI Search, Google Search, Google Maps, private data) and RAG to enhance reliability.
- ❌ **Don't:** ship a single-agent toy — judges want **multi-agent collaboration** with clear business value.

## Reference resources from Devpost
- **ADK** — `https://adk.dev/`
- **The Complete Resource Guide** — see Devpost Additional Details page (we should fetch this URL once we have it)
