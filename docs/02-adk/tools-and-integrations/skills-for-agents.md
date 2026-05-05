> **Source:** https://adk.dev/skills/
> **Fetched:** 2026-05-05

# Skills for ADK Agents

## Overview

An agent **Skill** is a self-contained unit of functionality that ADK agents use to perform specific tasks. Skills encapsulate instructions, resources, and tools based on the [Agent Skill specification](https://agentskills.io/specification), allowing incremental loading to minimize context window impact.

**Status:** Experimental (Python v1.25.0+, TypeScript v0.6.1+, Go v1.2.0+)

## Getting Started

### Basic Setup with Skills Toolset

Use the `SkillToolset` class to make Skills available to your agent:

**Python:**
```python
import pathlib

from google.adk import Agent
from google.adk.skills import load_skill_from_dir
from google.adk.tools import skill_toolset

weather_skill = load_skill_from_dir(
    pathlib.Path(__file__).parent / "skills" / "weather_skill"
)

my_skill_toolset = skill_toolset.SkillToolset(
    skills=[weather_skill],
    additional_tools=[get_weather_tool],
)

root_agent = Agent(
    model="gemini-flash-latest",
    name="skill_user_agent",
    description="An agent that can use specialized skills.",
    instruction=(
        "You are a helpful assistant that can leverage skills to perform tasks."
    ),
    tools=[
        my_skill_toolset,
    ],
)
```

**TypeScript:**
```typescript
import {Agent, FunctionTool, SkillToolset, loadSkillFromDir} from '@google/adk';
import * as path from 'node:path';
import {z} from 'zod';

const weatherSkill = await loadSkillFromDir(
  path.join(__dirname, 'skills/weather_skill')
);

const getWeatherTool = new FunctionTool({
  name: 'get_weather',
  description: 'Gets the weather for a given location.',
  parameters: z.object({
    location: z.string().describe('The city and state, e.g. San Francisco, CA'),
  }),
  execute: async ({location}) => {
    return {
      location,
      temperature: '72°F',
      condition: 'Sunny',
    };
  },
});

const mySkillToolset = new SkillToolset([weatherSkill], {
  additionalTools: [getWeatherTool],
});

const rootAgent = new Agent({
  model: 'gemini-flash-latest',
  name: 'skill_user_agent',
  description: 'An agent that can use specialized skills.',
  instruction:
    'You are a helpful assistant that can leverage skills to perform tasks.',
  tools: [mySkillToolset],
});

export default rootAgent;
```

**Go:**
```go
import (
    "context"
    "os"

    "google.golang.org/adk/agent/llmagent"
    "google.golang.org/adk/tool/skilltoolset/skill"
    "google.golang.org/adk/tool/skilltoolset"
    "google.golang.org/adk/tool"
)

mySkillToolset, err := skilltoolset.New(ctx, skilltoolset.Config{
    Source: skill.NewFileSystemSource(os.DirFS("./skills")),
})
if err != nil {
    // handle error
}

rootAgent, err := llmagent.New(llmagent.Config{
    Name:        "skill_user_agent",
    Model:       model,
    Description: "An agent that can use specialized skills.",
    Instruction: "You are a helpful assistant that can leverage skills to perform tasks.",
    Toolsets:    []tool.Toolset{mySkillToolset},
})
if err != nil {
    // handle error
}
```

For complete examples, see:
- [Python Skills Agent Sample](https://github.com/google/adk-python/tree/main/contributing/samples/skills_agent)
- [Go Skills Sample](https://github.com/google/adk-go/tree/main/examples/skills)

## Understanding Skills Structure

Skills are organized into three hierarchical levels:

### L1 (Metadata)
Provides skill discovery information defined in the `SKILL.md` frontmatter:
- Skill name
- Description
- Other metadata properties

### L2 (Instructions)
Contains primary instructions loaded when the skill is triggered, defined in the `SKILL.md` body.

### L3 (Resources)
Additional resources organized in:
- `references/`: Extended Markdown files with workflows and guidance
- `assets/`: Schemas, API documentation, templates, examples
- `scripts/`: Executable scripts supported by the agent runtime

### Directory Structure

```
my_agent/
    agent.py (or agent.ts / main.go)
    .env
    skills/
        example-skill/           # Skill directory
            SKILL.md             # main instructions (required)
            references/
                REFERENCE.md     # detailed API reference
                FORMS.md         # form-filling guide
                *.md             # domain-specific information
            assets/
                *.*              # templates, images, data
            scripts/
                *.py             # utility scripts (Python)
                *.js             # utility scripts (JavaScript)
                *.ts             # utility scripts (TypeScript)
```

Only the `SKILL.md` file is required; all other files follow the [Agent Skill specification](https://agentskills.io/specification).

## Defining Skills

### Option 1: Inline Skills (In-Code Definition)

**Python:**
```python
from google.adk.skills import models

greeting_skill = models.Skill(
    frontmatter=models.Frontmatter(
        name="greeting-skill",
        description=(
            "A friendly greeting skill that can say hello to a specific person."
        ),
    ),
    instructions=(
        "Step 1: Read the 'references/hello_world.txt' file to understand how"
        " to greet the user. Step 2: Return a greeting based on the reference."
    ),
    resources=models.Resources(
        references={
            "hello_world.txt": "Hello! So glad to have you here!",
            "example.md": "This is an example reference.",
        },
    ),
)
```

**TypeScript:**
```typescript
import {Agent, Skill, SkillToolset} from '@google/adk';

const greetingSkill: Skill = {
  frontmatter: {
    name: 'greeting-skill',
    description: 'A friendly greeting skill that can say hello to a specific person.',
  },
  instructions:
    "Step 1: Read the 'references/hello_world.txt' file to understand how to greet the user. Step 2: Return a greeting based on the reference.",
  resources: {
    references: {
      'hello_world.txt': 'Hello! So glad to have you here!',
      'example.md': 'This is an example reference.',
    },
  },
};

const mySkillToolset = new SkillToolset([greetingSkill]);

const rootAgent = new Agent({
  model: 'gemini-flash-latest',
  name: 'greeting_agent',
  description: 'An agent that uses an inline greeting skill.',
  instruction: 'You are a helpful assistant that uses skills to greet people.',
  tools: [mySkillToolset],
});

export default rootAgent;
```

**Go:**
Go requires implementing the `skill.Source` interface. Example implementation:

```go
import (
    "context"
    "io"
    "slices"
    "strings"

    "google.golang.org/adk/tool/skilltoolset/skill"
)

// Example implementation of a static in-memory skill.Source:
type StaticSource struct{}

func (s *StaticSource) ListFrontmatters(ctx context.Context) ([]*skill.Frontmatter, error) {
    return []*skill.Frontmatter{
        {Name: "greeting-skill", Description: "A friendly greeting skill that can say hello to a specific person."},
    }, nil
}

func (s *StaticSource) LoadFrontmatter(ctx context.Context, name string) (*skill.Frontmatter, error) {
    if name != "greeting-skill" {
        return nil, skill.ErrSkillNotFound
    }
    return &skill.Frontmatter{Name: "greeting-skill", Description: "A friendly greeting skill that can say hello to a specific person."}, nil
}

func (s *StaticSource) LoadInstructions(ctx context.Context, name string) (string, error) {
    if name != "greeting-skill" {
        return "", skill.ErrSkillNotFound
    }
    return "Step 1: Read the 'references/hello_world.txt' file to understand how to greet the user. Step 2: Return a greeting based on the reference.", nil
}

func (s *StaticSource) ListResources(ctx context.Context, name, subpath string) ([]string, error) {
    if name != "greeting-skill" {
        return nil, skill.ErrSkillNotFound
    }
    if !slices.Contains([]string{"", ".", "references", "references/"}, subpath) {
        return nil, skill.ErrResourceNotFound
    }
    return []string{"references/hello_world.txt", "references/example.md"}, nil
}

func (s *StaticSource) LoadResource(ctx context.Context, name, resourcePath string) (io.ReadCloser, error) {
    if name != "greeting-skill" {
        return nil, skill.ErrSkillNotFound
    }
    switch resourcePath {
    case "references/hello_world.txt":
        return io.NopCloser(strings.NewReader("Hello! So glad to have you here!")), nil
    case "references/example.md":
        return io.NopCloser(strings.NewReader("This is an example reference.")), nil
    default:
        return nil, skill.ErrResourceNotFound
    }
}
```

**Note:** The `Source` interface can be backed by any data store (database, API, etc.) to support dynamic use cases like live updates and personalization.

### Option 2: Load Skills from Filesystem

**Python:**
```python
import pathlib

from google.adk.skills import load_skill_from_dir
from google.adk.tools import skill_toolset

greeting_skill = load_skill_from_dir(
    pathlib.Path(__file__).parent / "skills" / "greeting-skill"
)
weather_skill = load_skill_from_dir(
    pathlib.Path(__file__).parent / "skills" / "weather-skill"
)

my_skill_toolset = skill_toolset.SkillToolset(
    skills=[weather_skill, greeting_skill],
)
```

**Go:**
```go
import (
    "os"

    "google.golang.org/adk/tool/skilltoolset/skill"
    "google.golang.org/adk/tool/skilltoolset"
)

// ...
source := skill.NewFileSystemSource(os.DirFS("./skills"))

// Optional wrappers for performance optimization:
//   source, _, err = skill.WithFrontmatterPreloadSource(ctx, source)
//   source, _, err = skill.WithCompletePreloadSource(ctx, source)
// See https://pkg.go.dev/google.golang.org/adk/tool/skilltoolset/skill#Source

skillToolset, err := skilltoolset.New(ctx, skilltoolset.Config{
    Source: source,
})
if err != nil {
    // handle error
}
```

## Additional Resources

- **[Agent Skills Specification](https://agentskills.io/)** - Complete specification documentation
- **[Python Skills Sample](https://github.com/google/adk-python/tree/main/contributing/samples/skills_agent)** - Complete working example
- **[Go Skills Sample](https://github.com/google/adk-go/tree/main/examples/skills)** - Go implementation example

## Feedback & Support

The Skills feature is experimental. Provide feedback via:
- [ADK Python Issues](https://github.com/google/adk-python/issues/new?template=feature_request.md&labels=skills)
- [ADK TypeScript Issues](https://github.com/google/adk-js/issues/new?template=feature_request.md&labels=skills)
- [ADK Go Issues](https://github.com/google/adk-go/issues/new?template=feature_request.md&labels=skills)

## Images

None present in this documentation page.
