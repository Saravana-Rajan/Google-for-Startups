# hirejays-mcp-heygen

A standards-compliant **Model Context Protocol (MCP)** server that wraps the
[HeyGen Streaming Avatar API](https://docs.heygen.com/reference/streaming-avatar-api).
It is consumed by the HireJays ADK avatar interviewer agents (Arjun / Vikram /
Ananya) so they can drive a live streaming avatar through standard MCP tool
calls.

> Folder note: this directory is `mcp-servers/heygen/` (kebab-case) on disk,
> but it is shipped as a **standalone installable Python package** named
> `hirejays-mcp-heygen` (importable as `hirejays_mcp_heygen`). That avoids
> any `sys.path` gymnastics with the parent `aanya` project.

---

## Install

```bash
cd mcp-servers/heygen
pip install -e .
# or, for a frozen prod install:
pip install -r requirements.txt && pip install .
```

Python `>=3.11` is required.

---

## Configuration

| Env var                    | Default                      | Notes                                                   |
| -------------------------- | ---------------------------- | ------------------------------------------------------- |
| `HEYGEN_API_KEY`           | _(empty)_                    | Empty value activates **stub mode** (no live HTTP).     |
| `HEYGEN_API_BASE`          | `https://api.heygen.com`     | Override for staging / mock servers.                    |
| `HEYGEN_TIMEOUT_SECONDS`   | `30`                         | Outbound HTTP timeout.                                  |

### Stub mode

If `HEYGEN_API_KEY` is empty, every tool returns a deterministic synthetic
payload (e.g. `session_id="stub-heygen-sess-XXXXXXXX"`, fake LiveKit URL,
fake avatar/voice catalogue). Every stub call is logged at `INFO` level on
stderr. This lets demos and tests run without burning HeyGen quota.

---

## Run

### stdio (local dev / Claude Code / ADK)

```bash
python -m hirejays_mcp_heygen --transport stdio
```

### Streamable HTTP (Cloud Run)

```bash
python -m hirejays_mcp_heygen --transport http --host 0.0.0.0 --port 9001
```

The HTTP server mounts the MCP endpoint at `POST /mcp`.

### Docker

```bash
docker build -t hirejays-mcp-heygen .
docker run --rm -p 9001:9001 \
  -e HEYGEN_API_KEY="$HEYGEN_API_KEY" \
  hirejays-mcp-heygen
```

---

## Tools exposed

| Tool                                | Inputs                                   | Output                                                |
| ----------------------------------- | ---------------------------------------- | ----------------------------------------------------- |
| `heygen.create_streaming_session`   | `avatar_id`, `voice_id`, `quality?`      | `{session_id, livekit_url, livekit_token}`            |
| `heygen.speak`                      | `session_id`, `text`, `task_type?`       | `{task_id, status}`                                   |
| `heygen.list_avatars`               | _(none)_                                 | `{avatars: [{avatar_id, name, gender, default_voice_id, preview_url}]}` |
| `heygen.list_voices`                | _(none)_                                 | `{voices: [{voice_id, name, gender, language, preview_url}]}`           |
| `heygen.close_session`              | `session_id`                             | `{closed: bool}`                                      |
| `heygen.get_session_status`         | `session_id`                             | `{status, quality, viewers}`                          |

### Sample tool-call payloads

```json
{
  "name": "heygen.create_streaming_session",
  "arguments": {
    "avatar_id": "stub-avatar-arjun",
    "voice_id": "stub-voice-en-in-male",
    "quality": "high"
  }
}
```

```json
{
  "name": "heygen.speak",
  "arguments": {
    "session_id": "stub-heygen-sess-1234abcd",
    "text": "Hi Sarah, welcome to the HireJays technical screen. Shall we begin?",
    "task_type": "talk"
  }
}
```

---

## Registering the server

### Claude Code / Claude Desktop (`mcp.json`)

```json
{
  "mcpServers": {
    "heygen": {
      "command": "python",
      "args": ["-m", "hirejays_mcp_heygen", "--transport", "stdio"],
      "env": {
        "HEYGEN_API_KEY": "${HEYGEN_API_KEY}"
      }
    }
  }
}
```

### Gemini CLI

```bash
gemini mcp add heygen \
  --command python \
  --args "-m hirejays_mcp_heygen --transport stdio" \
  --env HEYGEN_API_KEY=$HEYGEN_API_KEY
```

### Google ADK (Python) — used by HireJays avatar agents

```python
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool.mcp_toolset import (
    MCPToolset,
    StdioServerParameters,
)

heygen_toolset = MCPToolset(
    connection_params=StdioServerParameters(
        command="python",
        args=["-m", "hirejays_mcp_heygen", "--transport", "stdio"],
        env={"HEYGEN_API_KEY": os.environ.get("HEYGEN_API_KEY", "")},
    ),
    # Restrict which tools this agent can see:
    tool_filter=[
        "heygen.create_streaming_session",
        "heygen.speak",
        "heygen.close_session",
    ],
)

arjun_agent = LlmAgent(
    name="arjun_interviewer",
    model="gemini-2.5-flash",
    instruction="You are Arjun, a senior tech interviewer ...",
    tools=[heygen_toolset],
)
```

For the Cloud Run HTTP deployment, swap `StdioServerParameters` for
`SseServerParams` / `StreamableHttpServerParams` pointing at
`https://<run-url>/mcp`.

---

## Tests

```bash
pip install -e ".[dev]"
pytest
```

The integration test that hits the real HeyGen API is automatically
**skipped** unless `HEYGEN_API_KEY` is set.
