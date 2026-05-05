> **Source:** https://adk.dev/get-started/java/
> **Fetched:** 2026-05-05

# Java Quickstart for ADK

This documentation page provides a complete guide for getting started with Google's Agent Development Kit (ADK) for Java. It covers project setup, agent creation, configuration, and execution.

## Prerequisites

- **Java 17 or later**
- **Maven 3.9 or later**

## Project Structure

The documentation outlines a standard Maven directory layout with source files in `src/main/java/com/example/agent/` and configuration in `pom.xml`.

## Agent Implementation

A basic agent example demonstrates:
- Creating an `LlmAgent` with the Gemini API
- Implementing a function tool called `getCurrentTime()`
- Using schema annotations for tool documentation

## Dependencies

- `google-adk` artifact (version **1.2.0**) — core library
- Optional `google-adk-dev` dependency for the web debugging interface

## API Configuration

Users must obtain a Gemini API key from Google AI Studio and set it via the `GOOGLE_API_KEY` environment variable.

## Execution Options

Two runtime approaches are provided:

1. **Command-line interface** using Maven exec
2. **Web interface** via `AdkWebServer` on `localhost:8000`

## Important Note

> **Caution:** ADK Java v0.3.0 and lower is not compatible with Gemini 3 Pro Preview due to thought signature changes for function calling. Use Gemini 2.5 or lower models instead.

## Images

| Alt Text | URL |
|---|---|
| Agent Development Kit logo | https://adk.dev/assets/agent-development-kit.png |
| adk-run.png (command-line execution screenshot) | https://adk.dev/assets/adk-run.png |
| adk-web-dev-ui-chat.png (web interface screenshot) | https://adk.dev/assets/adk-web-dev-ui-chat.png |

---

> **Note:** This summary was extracted via WebFetch which condensed the page. For the full code samples and verbatim configuration, see the original at https://adk.dev/get-started/java/ and the multi-tool agent tutorial at https://adk.dev/tutorials/multi-tool-agent/ (which includes a complete Java implementation).
