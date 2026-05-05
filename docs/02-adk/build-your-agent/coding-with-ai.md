> **Source:** https://adk.dev/tutorials/coding-with-ai/
> **Fetched:** 2026-05-05

# Coding with AI

The Agent Development Kit documentation provides guidance on using AI coding assistants to build agents. The page presents three main approaches for integrating AI development support.

## Key Resources

### Agents CLI in Agent Platform

A command-line tool with scaffolding commands and deployment utilities. Installation happens via:

```bash
uvx google-agents-cli setup
```

### ADK Docs MCP Server

Connects coding tools to documentation through Model Context Protocol servers, available for Gemini CLI, Antigravity, Claude Code, and Cursor among other MCP-compatible tools.

### Machine-Readable Documentation

Follows the `llms.txt` standard, with files available at:
- `https://adk.dev/llms.txt` (index)
- `https://adk.dev/llms-full.txt` (complete documentation)

## CLI Commands

The setup provides tools for:
- **Project creation** (`scaffold create`)
- **Deployment** (`deploy`)
- **Evaluation** (`eval`)
- **Gemini Enterprise publishing** (`publish`)

## Development Skills

Post-installation, developers access specialized skills covering:
- Workflow development
- Python API references
- Project scaffolding
- Evaluation methodology
- Deployment across multiple platforms
- Observability features including logging and tracing

## Integration Methods

Different editors require specific configuration approaches:
- Some use command-line installation (Gemini CLI)
- Others require JSON configuration files (Antigravity, Cursor) for MCP server setup

## Images

| Alt Text | URL |
|---|---|
| Agent Development Kit logo | https://adk.dev/assets/agent-development-kit.png |

---

> **Note:** This page was returned as a summary by WebFetch. For verbatim editor configuration JSON snippets and complete CLI option listings, see the original at https://adk.dev/tutorials/coding-with-ai/.
