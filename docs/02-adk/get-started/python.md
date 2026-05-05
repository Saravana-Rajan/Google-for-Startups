> **Source:** https://adk.dev/get-started/python/
> **Fetched:** 2026-05-05

# Python Quickstart for ADK

## Prerequisites

Before starting, ensure you have:
- Python 3.10 or later
- `pip` for installing packages

## Installation

Install ADK:

```bash
pip install google-adk
```

Create a Python virtual environment:

```bash
python3 -m venv .venv
```

Activate the virtual environment:

Windows CMD:
```bash
.venv\Scripts\activate.bat
```

Windows PowerShell:
```bash
.venv\Scripts\Activate.ps1
```

macOS / Linux:
```bash
source .venv/bin/activate
```

## Create an agent project

Run the initialization command:

```bash
adk create my_agent
```

### Explore the agent project

The generated project contains:

```
my_agent/
    agent.py      # main agent code
    .env          # API keys or project IDs
    __init__.py
```

## Update your agent project

Add a tool function and configure the root agent in `agent.py`:

```python
from google.adk.agents.llm_agent import Agent

# Mock tool implementation
def get_current_time(city: str) -> dict:
    """Returns the current time in a specified city."""
    return {"status": "success", "city": city, "time": "10:30 AM"}

root_agent = Agent(
    model='gemini-flash-latest',
    name='root_agent',
    description="Tells the current time in a specified city.",
    instruction="You are a helpful assistant that tells the current time in cities. Use the 'get_current_time' tool for this purpose.",
    tools=[get_current_time],
)
```

### Set your API key

Set your Gemini API key (obtain from [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)):

```bash
echo 'GOOGLE_API_KEY="YOUR_API_KEY"' > .env
```

> **Note:** ADK supports multiple AI models. For configuration details, see [https://adk.dev/agents/models](https://adk.dev/agents/models).

## Run your agent

### Run with command-line interface

```bash
adk run my_agent
```

### Run with web interface

```bash
adk web --port 8000
```

Access the interface at http://localhost:8000

> **Important:** ADK Web is for development only, not production use.

## Next: Build your agent

- [Build Your Agent Tutorials](https://adk.dev/tutorials/)
- [TypeScript Guide](https://adk.dev/get-started/typescript/)

---

## Images

| Alt Text | URL |
|---|---|
| adk-run.png | https://adk.dev/assets/adk-run.png |
| adk-web-dev-ui-chat.png | https://adk.dev/assets/adk-web-dev-ui-chat.png |
| Agent Development Kit logo | https://adk.dev/assets/agent-development-kit.png |
