> **Source:** https://adk.dev/get-started/installation/
> **Fetched:** 2026-05-05

# Installing ADK (Advanced Setup)

## Python Setup

### Create & activate virtual environment

```bash
python3 -m venv .venv
```

Activation Commands:

```bash
# Mac / Linux
source .venv/bin/activate

# Windows CMD:
.venv\Scripts\activate.bat

# Windows PowerShell:
.venv\Scripts\Activate.ps1
```

### Install ADK

```bash
pip install google-adk
```

Verification (optional):

```bash
pip show google-adk
```

---

## TypeScript Setup

### Install ADK and ADK DevTools

```bash
npm install @google/adk @google/adk-devtools
```

---

## Go Setup

### Create a new Go module

```bash
go mod init example.com/my-agent
```

### Install ADK

```bash
go get google.golang.org/adk
```

This adds ADK as a dependency to `go.mod`.

**Verification**: Check `go.mod` for the `google.golang.org/adk` entry.

---

## Java Setup

Requires either Maven or Gradle. Two core packages:
- `google-adk` — Core library
- `google-adk-dev` — Optional SpringBoot server for running agents

### Maven Configuration

```xml
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>

    <groupId>com.example.agent</groupId>
    <artifactId>adk-agents</artifactId>
    <version>1.0-SNAPSHOT</version>

    <!-- Specify the version of Java you'll be using -->
    <properties>
        <maven.compiler.source>17</maven.compiler.source>
        <maven.compiler.target>17</maven.compiler.target>
        <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
    </properties>

    <dependencies>
        <!-- The ADK core dependency -->
        <dependency>
            <groupId>com.google.adk</groupId>
            <artifactId>google-adk</artifactId>
            <version>1.2.0</version>
        </dependency>
        <!-- The ADK dev web UI to debug your agent -->
        <dependency>
            <groupId>com.google.adk</groupId>
            <artifactId>google-adk-dev</artifactId>
            <version>1.2.0</version>
        </dependency>
    </dependencies>
</project>
```

### Gradle Configuration

```gradle
dependencies {
    implementation 'com.google.adk:google-adk:1.2.0'
    implementation 'com.google.adk:google-adk-dev:1.2.0'
}
```

> **Note:** Configure Gradle to pass `-parameters` to `javac` or use `@Schema(name = "...")`.

---

## Next Steps

- Explore the **Get started** guides at https://adk.dev/get-started/

---

## Related Navigation Links

- https://adk.dev/ (Home)
- https://adk.dev/get-started/ (Build Agents)
- https://adk.dev/runtime/ (Run Agents)
- https://adk.dev/api-reference/ (Reference)
- https://github.com/google/adk-python
- https://github.com/google/adk-js
- https://github.com/google/adk-go
- https://github.com/google/adk-java

## Images

| Alt Text | URL |
|---|---|
| Agent Development Kit logo | https://adk.dev/assets/agent-development-kit.png |
