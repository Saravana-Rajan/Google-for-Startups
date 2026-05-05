> **Source:** https://adk.dev/get-started/go/
> **Fetched:** 2026-05-05

# Go Quickstart for ADK

This guide demonstrates how to set up and run Agent Development Kit for Go.

**Prerequisites:** Go 1.24.4+ and ADK Go v0.2.0+.

## Create an Agent Project

### Project Structure

```
my_agent/
    agent.go      # main agent code
    .env          # API keys or project IDs
```

Setup commands.

Windows:
```batch
mkdir my_agent
type nul > my_agent\agent.go
type nul > my_agent\env.bat
```

macOS/Linux:
```bash
mkdir -p my_agent/ && \
    touch my_agent/agent.go && \
    touch my_agent/.env
```

### Define the Agent Code

Add this code to `my_agent/agent.go`:

```go
package main

import (
    "context"
    "log"
    "os"

    "google.golang.org/adk/agent"
    "google.golang.org/adk/agent/llmagent"
    "google.golang.org/adk/cmd/launcher"
    "google.golang.org/adk/cmd/launcher/full"
    "google.golang.org/adk/model/gemini"
    "google.golang.org/adk/tool"
    "google.golang.org/adk/tool/geminitool"
    "google.golang.org/genai"
)

func main() {
    ctx := context.Background()

    model, err := gemini.NewModel(ctx, "gemini-flash-latest", &genai.ClientConfig{
        APIKey: os.Getenv("GOOGLE_API_KEY"),
    })
    if err != nil {
        log.Fatalf("Failed to create model: %v", err)
    }

    timeAgent, err := llmagent.New(llmagent.Config{
        Name:        "hello_time_agent",
        Model:       model,
        Description: "Tells the current time in a specified city.",
        Instruction: "You are a helpful assistant that tells the current time in a city.",
        Tools: []tool.Tool{
            geminitool.GoogleSearch{},
        },
    })
    if err != nil {
        log.Fatalf("Failed to create agent: %v", err)
    }

    config := &launcher.Config{
        AgentLoader: agent.NewSingleLoader(timeAgent),
    }

    l := full.NewLauncher()
    if err = l.Execute(ctx, config, os.Args[1:]); err != nil {
        log.Fatalf("Run failed: %v\n\n%s", err, l.CommandLineSyntax())
    }
}
```

### Configure Project Dependencies

```bash
go mod init my-agent/main
go mod tidy
```

### Set Your API Key

Obtain a Gemini API key from [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

macOS/Linux (`.env`):
```bash
echo 'export GOOGLE_API_KEY="YOUR_API_KEY"' > .env
```

Windows (`env.bat`):
```batch
echo set GOOGLE_API_KEY="YOUR_API_KEY" > env.bat
```

## Run Your Agent

### Command-Line Interface

From the `my_agent/` directory:

```bash
source .env  # or env.bat on Windows
go run agent.go
```

This launches an interactive CLI interface for testing the agent.

![adk-run.png](https://adk.dev/assets/adk-run.png)

### Web Interface

From the `my_agent/` directory:

```bash
source .env  # or env.bat on Windows
go run agent.go web api webui
```

Access the web interface at http://localhost:8080. Select your agent from the upper left corner and submit requests through the chat interface.

![adk-web-dev-ui-chat.png](https://adk.dev/assets/adk-web-dev-ui-chat.png)

> **Important:** ADK Web is not meant for use in production deployments. Use for development and debugging only.

## Next Steps

Explore additional build guides at [https://adk.dev/tutorials/](https://adk.dev/tutorials/)

## Related Documentation

- **Models & Authentication:** https://adk.dev/agents/models
- **Google Search Integration:** https://adk.dev/integrations/google-search/
- **API Reference (Go):** https://pkg.go.dev/google.golang.org/adk

## Images

| Alt Text | URL |
|---|---|
| adk-run.png | https://adk.dev/assets/adk-run.png |
| adk-web-dev-ui-chat.png | https://adk.dev/assets/adk-web-dev-ui-chat.png |
