> **Source:** https://adk.dev/tools-custom/mcp-tools/
> **Fetched:** 2026-05-05

# MCP Tools with ADK

## Overview

The Model Context Protocol (MCP) is "an open standard designed to standardize how Large Language Models like Gemini and Claude communicate with external applications" to expose data, prompts, and tools through a client-server architecture.

ADK supports two integration patterns:
1. **ADK as MCP Client**: Agents use external MCP servers via `McpToolset`
2. **ADK as MCP Server**: Wrapping ADK tools for consumption by any MCP client

## Core Supported Features

### Connection Types
- **Stdio**: Local process communication (best for development/containers)
- **SSE/HTTP**: Network-based remote servers (production-scale deployments)

### Authentication
Remote connections support custom headers:
```python
headers={
    "X-Goog-Api-Key": api_key,
    "Authorization": "Bearer token",
    "Content-Type": "application/json"
}
```

## Quick Registration Examples

### Python - Stdio MCP Server
```python
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

root_agent = LlmAgent(
    model='gemini-flash-latest',
    name='filesystem_assistant_agent',
    instruction='Help the user manage their files.',
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command='npx',
                    args=["-y", "@modelcontextprotocol/server-filesystem", "/path/to/folder"],
                ),
            ),
            tool_filter=['list_directory', 'read_file']  # Optional filtering
        )
    ],
)
```

### Python - Remote HTTP Server
```python
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams

McpToolset(
    connection_params=StreamableHTTPConnectionParams(
        url="https://mapstools.googleapis.com/mcp",
        headers={
            "X-Goog-Api-Key": "YOUR_KEY",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        }
    )
)
```

### Java - Stdio Connection
```java
import com.google.adk.tools.mcp.McpToolset;
import com.google.adk.tools.mcp.StdioServerParameters;

StdioServerParameters serverParams = StdioServerParameters.builder()
    .command("npx")
    .args(List.of("-y", "@modelcontextprotocol/server-filesystem", "/your/folder"))
    .build();

try (McpToolset toolset = new McpToolset(serverParams.toServerParameters())) {
    LlmAgent agent = LlmAgent.builder()
        .model("gemini-flash-latest")
        .name("enterprise_assistant")
        .tools(toolset)
        .build();
    // Use agent
}
```

### TypeScript - Stdio Connection
```typescript
import { LlmAgent, MCPToolset } from "@google/adk";

export const rootAgent = new LlmAgent({
    model: "gemini-flash-latest",
    name: "filesystem_assistant_agent",
    instruction: "Help the user manage their files.",
    tools: [
        new MCPToolset({
            type: "StdioConnectionParams",
            serverParams: {
                command: "npx",
                args: ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/folder"],
            },
        })
    ],
});
```

## Building MCP Servers with ADK Tools

### MCP Server Implementation
```python
import asyncio
import json
from mcp import types as mcp_types
from mcp.server.lowlevel import Server
import mcp.server.stdio

from google.adk.tools.function_tool import FunctionTool
from google.adk.tools.load_web_page import load_web_page
from google.adk.tools.mcp_tool.conversion_utils import adk_to_mcp_tool_type

app = Server("adk-tool-exposing-mcp-server")
adk_tool_to_expose = FunctionTool(load_web_page)

@app.list_tools()
async def list_mcp_tools() -> list[mcp_types.Tool]:
    mcp_tool_schema = adk_to_mcp_tool_type(adk_tool_to_expose)
    return [mcp_tool_schema]

@app.call_tool()
async def call_mcp_tool(name: str, arguments: dict) -> list[mcp_types.Content]:
    if name == adk_tool_to_expose.name:
        try:
            adk_tool_response = await adk_tool_to_expose.run_async(
                args=arguments,
                tool_context=None,
            )
            response_text = json.dumps(adk_tool_response, indent=2)
            return [mcp_types.TextContent(type="text", text=response_text)]
        except Exception as e:
            error_text = json.dumps({"error": str(e)})
            return [mcp_types.TextContent(type="text", text=error_text)]
    else:
        error_text = json.dumps({"error": f"Tool '{name}' not found"})
        return [mcp_types.TextContent(type="text", text=error_text)]

async def run_mcp_stdio_server():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, ...)

if __name__ == "__main__":
    asyncio.run(run_mcp_stdio_server())
```

## Deployment Requirements

### Critical: Synchronous Agent Definition
"When deploying agents with MCP tools, the agent and its McpToolset must be defined **synchronously** in your `agent.py` file."

Correct for deployment:
```python
root_agent = LlmAgent(
    model='gemini-flash-latest',
    tools=[McpToolset(...)]
)
```

Wrong - Won't work in production:
```python
async def get_agent():
    toolset = await create_mcp_toolset_async()
    return LlmAgent(tools=[toolset])
```

### Production Deployment Patterns

**Pattern 1 - Self-Contained Stdio (Containers)**
- Package MCP server in same container
- Requires Node.js/npm + Python in image
- Best for: Simple MCP servers, single-tenant deployments

**Pattern 2 - Remote HTTP/SSE (Scalable)**
- Deploy MCP server as separate Cloud Run service
- Use `StreamableHTTPConnectionParams` or `SseConnectionParams`
- Best for: High-scale deployments, multi-tenant systems

**Pattern 3 - GKE Sidecars**
- Deploy MCP server as sidecar container in same pod
- Use service discovery: `http://mcp-service.default.svc.cluster.local:8080`

### Security Best Practices
- Use `tool_filter` to restrict exposed tools in production
- Validate MCP tool inputs to prevent injection
- Restrict filesystem paths: `os.path.dirname(os.path.abspath(__file__))`
- Authenticate remote connections with headers/tokens
- Consider read-only tool filters for sensitive operations

## Images & Resources

- **FileSystem MCP Example**: https://adk.dev/assets/adk-tool-mcp-filesystem-adk-web-demo.png
- **Google Maps Grounding Lite**: https://adk.dev/assets/adk-tool-maps-lite-mcp-adk-web-demo.png
- **MCP Official Docs**: https://modelcontextprotocol.io/
- **MCP Specification**: https://modelcontextprotocol.io/specification/

## Language Support
- Python: v0.1.0+
- TypeScript: v0.2.0+
- Go: v0.1.0+
- Java: v0.1.0+
