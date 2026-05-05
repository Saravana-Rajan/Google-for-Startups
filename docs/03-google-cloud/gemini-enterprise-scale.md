# Gemini Enterprise Agent Platform — Scale Your Agents

> **Source:** `https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale`
> **Fetched:** 2026-05-05
> **Last updated upstream:** 2026-05-05 UTC

## Overview

The **Gemini Enterprise Agent Platform** provides comprehensive tools for deploying and managing AI agents at scale in production environments. Four critical operational areas:

1. **Serverless efficiency** — fully managed Agent Runtime for deployment without infrastructure management
2. **Context management** — Sessions and Memory Bank for conversation state and long-term memory
3. **Continuous quality improvement** — Example Store and Evaluation Service for testing and monitoring
4. **Secure sandbox execution** — Code Execution and Computer Use capabilities

## Agent Runtime

### Deployment and management
- **Deploy agents** — five deployment methods based on dev needs
- **Manage deployed agents** — handle agents post-deployment
- **Manage agent access** — control identity, service accounts, API keys, OAuth clients

### Monitoring
- **Tracing** — Cloud Trace integration for query analysis and operation tracking
- **Logging** — Cloud Logging setup for agent activity
- **Monitoring** — built-in metrics, custom metrics, alerts

### Framework support

The platform supports multiple agent frameworks:
- **Agent Development Kit (ADK)** ← what we'll use
- LangChain
- LangGraph
- LlamaIndex Query Pipeline
- Agent2Agent
- AG2
- Custom agents

### Security and performance
- **IAM agent identity** for access management
- **Agent Gateway** for secure traffic routing
- **Bidirectional streaming** for real-time apps
- Performance optimization through deployment parameters
- **Private Service Connect (PSC)** interface support

## Sessions

Sessions maintain conversation state through:
- ADK-based session management
- Console and API-based management
- IAM Conditions for access control

## Memory Bank

Long-term memory management featuring:
- Memory generation and ingestion
- Event processing
- Memory profiles and retrieval
- Revision tracking
- IAM Conditions for access control

Available via **API quickstart** or **ADK quickstart**.

## Code Execution

Enables agents to safely execute code and automate complex computational workflows through a secure sandbox environment.

---

## Notes for our Track 1 build

- **Agent Runtime is the production deploy target** if we want managed infrastructure (instead of bare Cloud Run). Sits above Cloud Run / GKE but is fully managed.
- **Memory Bank** is the official long-term memory primitive — use it instead of rolling our own.
- **Sessions** is the official conversation state primitive — use it instead of rolling our own.
- **Cloud Trace + Logging** integrations are free wins for the *Demo and Presentation* (20%) score — easy to show observability in the demo.
- The supported frameworks list confirms: if we need to bring in **LangChain or CrewAI** alongside ADK for some specific pattern, the platform supports that.
