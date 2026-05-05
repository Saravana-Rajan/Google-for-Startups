> **Source:** https://adk.dev/tools-custom/authentication/
> **Fetched:** 2026-05-05

# Authentication - Agent Development Kit (ADK)

## Overview

The ADK provides comprehensive authentication management for tools and services requiring access to protected resources. This documentation covers credential management strategies, framework components, and implementation patterns for both pre-built and custom tools.

## Authentication and Credential Management

### Recommended: Authentication Manager Services

"When deploying agents to production hosted environments, your agent's ability to properly authenticate to restricted tools and services becomes more challenging and more important to properly manage." For production deployments, use an authentication manager service that handles both storage of keys/secrets and management of OAuth tokens. The service should support 2-legged OAuth, 3-legged OAuth, and API key authentication methods.

### Self-Managed Authentication

For self-managed approaches:
- **API keys and secrets**: Use `.env` files locally (excluded from version control); employ secrets managers in production
- **Interactive authentication**: Implement client-side services for 3LO OAuth/OIDC with encrypted token storage in authenticated databases

### Secrets Manager Services

"For production environments, if you are not using an authentication manager service, you should store credentials in a dedicated secret manager service to protect that data." Services like Google Cloud Secret Manager keep secrets out of agent memory and provide secure retrieval when needed.

### Local Encrypted Secrets Storage

For less security-sensitive applications, encrypted local storage with robust encryption libraries and key management services is viable. Keep only short-lived access tokens in memory; retrieve long-lived credentials from encrypted storage as needed.

### In-Memory Secrets

"This method should only be used in the early development and testing of your agent." Credentials exist only in session memory via `InMemorySessionService` and are not persisted.

## Framework Components

### AuthScheme and AuthCredential

**AuthScheme** defines how an API expects authentication (API Key in header, OAuth 2.0 Bearer token, etc.). Supported types align with OpenAPI 3.0:
- `APIKey`
- `HTTPBearer`
- `OAuth2`
- `OpenIdConnectWithConfig`

**AuthCredential** holds initial authentication information needed to start the process, including:
- `auth_type` (API_KEY, OAUTH2, SERVICE_ACCOUNT, OPEN_ID_CONNECT, HTTP)
- Type-specific configuration (OAuth2Auth, service account JSON, etc.)

### Supported Initial Credential Types

| Type | Description |
|------|-------------|
| **API_KEY** | Simple key-value authentication; no exchange required |
| **HTTP** | Basic Auth or Bearer tokens; bearer tokens need no exchange |
| **OAUTH2** | Standard OAuth 2.0 flows with client ID/secret/scopes; triggers interactive flow |
| **OPEN_ID_CONNECT** | OpenID Connect authentication; requires configuration and user interaction |
| **SERVICE_ACCOUNT** | Google Cloud Service Account credentials; exchanges for Bearer token |

## Tools and Integrations Quick Guide

| Tool/Toolset | Configuration |
|--------------|---------------|
| **RestApiTool** | Set `auth_scheme` and `auth_credential` during initialization |
| **OpenAPIToolset** | Set `auth_scheme` and `auth_credential` during initialization |
| **APIHubToolset** | Set `auth_scheme` and `auth_credential` if required |
| **ApplicationIntegrationToolset** | Set `auth_scheme` and `auth_credential` if required |
| **GoogleApiToolSet** | Use toolset-specific authentication methods |

## Journey 1: Using Authenticated Pre-Built Tools

### 1. Configuring Tools with Authentication

#### API Key Example

```python
from google.adk.tools.openapi_tool.auth.auth_helpers import token_to_scheme_credential
from google.adk.tools.openapi_tool.openapi_spec_parser.openapi_toolset import OpenAPIToolset

auth_scheme, auth_credential = token_to_scheme_credential(
    "apikey", "query", "apikey", "YOUR_API_KEY_STRING"
)
sample_api_toolset = OpenAPIToolset(
    spec_str="...",
    spec_str_type="yaml",
    auth_scheme=auth_scheme,
    auth_credential=auth_credential,
)
```

#### OAuth2 Example

```python
from google.adk.tools.openapi_tool.openapi_spec_parser.openapi_toolset import OpenAPIToolset
from fastapi.openapi.models import OAuth2, OAuthFlowAuthorizationCode, OAuthFlows
from google.adk.auth import AuthCredential, AuthCredentialTypes, OAuth2Auth

auth_scheme = OAuth2(
    flows=OAuthFlows(
        authorizationCode=OAuthFlowAuthorizationCode(
            authorizationUrl="https://accounts.google.com/o/oauth2/auth",
            tokenUrl="https://oauth2.googleapis.com/token",
            scopes={
                "https://www.googleapis.com/auth/calendar": "calendar scope"
            },
        )
    )
)
auth_credential = AuthCredential(
    auth_type=AuthCredentialTypes.OAUTH2,
    oauth2=OAuth2Auth(
        client_id=YOUR_OAUTH_CLIENT_ID,
        client_secret=YOUR_OAUTH_CLIENT_SECRET
    ),
)

calendar_api_toolset = OpenAPIToolset(
    spec_str=google_calendar_openapi_spec_str,
    spec_str_type='yaml',
    auth_scheme=auth_scheme,
    auth_credential=auth_credential,
)
```

#### Service Account Example

```python
from google.adk.tools.openapi_tool.auth.auth_helpers import service_account_dict_to_scheme_credential
from google.adk.tools.openapi_tool.openapi_spec_parser.openapi_toolset import OpenAPIToolset

service_account_cred = json.loads(service_account_json_str)
auth_scheme, auth_credential = service_account_dict_to_scheme_credential(
    config=service_account_cred,
    scopes=["https://www.googleapis.com/auth/cloud-platform"],
)
sample_toolset = OpenAPIToolset(
    spec_str=sa_openapi_spec_str,
    spec_str_type='json',
    auth_scheme=auth_scheme,
    auth_credential=auth_credential,
)
```

#### OpenID Connect Example

```python
from google.adk.auth.auth_schemes import OpenIdConnectWithConfig
from google.adk.auth.auth_credential import AuthCredential, AuthCredentialTypes, OAuth2Auth
from google.adk.tools.openapi_tool.openapi_spec_parser.openapi_toolset import OpenAPIToolset

auth_scheme = OpenIdConnectWithConfig(
    authorization_endpoint=OAUTH2_AUTH_ENDPOINT_URL,
    token_endpoint=OAUTH2_TOKEN_ENDPOINT_URL,
    scopes=['openid', 'YOUR_OAUTH_SCOPES']
)
auth_credential = AuthCredential(
    auth_type=AuthCredentialTypes.OPEN_ID_CONNECT,
    oauth2=OAuth2Auth(
        client_id="...",
        client_secret="...",
    )
)

userinfo_toolset = OpenAPIToolset(
    spec_str=content,
    spec_str_type='yaml',
    auth_scheme=auth_scheme,
    auth_credential=auth_credential,
)
```

#### Google API Toolsets

```python
from google.adk.tools.google_api_tool import calendar_tool_set

client_id = "YOUR_GOOGLE_OAUTH_CLIENT_ID.apps.googleusercontent.com"
client_secret = "YOUR_GOOGLE_OAUTH_CLIENT_SECRET"

calendar_tool_set.configure_auth(
    client_id=oauth_client_id,
    client_secret=oauth_client_secret
)
```

### 2. Handling Interactive OAuth/OIDC Flow (Client-Side)

#### Step 1: Detect Authentication Request

```python
from google.adk.events import Event
from google.adk.auth import AuthConfig

def get_auth_request_function_call(event: Event):
    """Get the special auth request function call from the event"""
    if not event.content or not event.content.parts:
        return
    for part in event.content.parts:
        if (
            part
            and part.function_call
            and part.function_call.name == 'adk_request_credential'
            and event.long_running_tool_ids
            and part.function_call.id in event.long_running_tool_ids
        ):
            return part.function_call

def get_auth_config(auth_request_function_call):
    """Extracts the AuthConfig object from the arguments"""
    if not auth_request_function_call.args or not (
        auth_config := auth_request_function_call.args.get('authConfig')
    ):
        raise ValueError(f'Cannot get auth config from function call')
    if isinstance(auth_config, dict):
        auth_config = AuthConfig.model_validate(auth_config)
    elif not isinstance(auth_config, AuthConfig):
        raise ValueError('auth_config is not an instance of AuthConfig.')
    return auth_config

# In main loop:
events_async = runner.run_async(
    session_id=session.id, user_id='user', new_message=content
)

auth_request_function_call_id, auth_config = None, None

async for event in events_async:
    if (auth_request_function_call := get_auth_request_function_call(event)):
        print("--> Authentication required by agent.")
        auth_request_function_call_id = auth_request_function_call.id
        auth_config = get_auth_config(auth_request_function_call)
        break

if not auth_request_function_call_id:
    print("\nAuth not required or agent finished.")
    return
```

#### Step 2: Redirect User for Authorization

```python
# Get the base authorization URL from AuthConfig
base_auth_uri = auth_config.exchanged_auth_credential.oauth2.auth_uri

if base_auth_uri:
    redirect_uri = 'http://localhost:8000/callback'  # Must match OAuth client config
    auth_request_uri = base_auth_uri + f'&redirect_uri={redirect_uri}'
    # Direct user to auth_request_uri in browser
else:
    print("ERROR: Auth URI not found in auth_config.")
```

#### Step 3: Handle Redirect Callback

Your web server receives the callback at the `redirect_uri` with authorization code in query parameters. Capture the full callback URL containing the code.

#### Step 4: Send Authentication Result Back to ADK

```python
# Get callback URL from user (e.g., from web handler)
auth_response_uri = await get_user_input(
    f'Paste the full callback URL here:\n> '
)
auth_response_uri = auth_response_uri.strip()

if not auth_response_uri:
    print("Callback URL not provided. Aborting.")
    return

# Update AuthConfig with callback details
auth_config.exchanged_auth_credential.oauth2.auth_response_uri = auth_response_uri
auth_config.exchanged_auth_credential.oauth2.redirect_uri = redirect_uri

# Construct FunctionResponse Content object
auth_content = types.Content(
    role='user',
    parts=[
        types.Part(
            function_response=types.FunctionResponse(
                id=auth_request_function_call_id,
                name='adk_request_credential',
                response=auth_config.model_dump()
            )
        )
    ],
)

# Resume execution with authentication
print("\nSubmitting authentication details back to the agent...")
events_async_after_auth = runner.run_async(
    session_id=session.id,
    user_id='user',
    new_message=auth_content,
)

# Process final agent output
print("\n--- Agent Response after Authentication ---")
async for event in events_async_after_auth:
    print(event)
```

**Note on Resume Feature**: If using the Resume feature, include the same `invocation_id` with the authorization response as the request that generated it.

#### Step 5: ADK Token Exchange and Tool Retry

ADK automatically:
1. Receives the FunctionResponse for `adk_request_credential`
2. Exchanges authorization code for access token using the callback URL
3. Stores tokens in session state
4. Retries the original tool call with valid tokens
5. Returns actual tool results to agent

## Journey 2: Building Custom FunctionTools with Authentication

### Prerequisites

Function signature must include `tool_context: ToolContext` for accessing authentication mechanisms:

```python
from google.adk.tools import FunctionTool, ToolContext

def my_authenticated_tool_function(param1: str, ..., tool_context: ToolContext) -> dict:
    # ... your logic ...
    pass

my_tool = FunctionTool(func=my_authenticated_tool_function)
```

### Authentication Logic Implementation

#### Step 1: Check for Cached Credentials

```python
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

TOKEN_CACHE_KEY = "my_tool_tokens"
SCOPES = ["scope1", "scope2"]

creds = None
cached_token_info = tool_context.state.get(TOKEN_CACHE_KEY)
if cached_token_info:
    try:
        creds = Credentials.from_authorized_user_info(cached_token_info, SCOPES)
        if not creds.valid and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            tool_context.state[TOKEN_CACHE_KEY] = json.loads(creds.to_json())
        elif not creds.valid:
            creds = None
            tool_context.state[TOKEN_CACHE_KEY] = None
    except Exception as e:
        print(f"Error loading/refreshing cached creds: {e}")
        creds = None
        tool_context.state[TOKEN_CACHE_KEY] = None

if creds and creds.valid:
    # Skip to Step 5: Make Authenticated API Call
    pass
else:
    # Proceed to Step 2
    pass
```

#### Step 2: Check for Auth Response from Client

```python
exchanged_credential = tool_context.get_auth_response(AuthConfig(
    auth_scheme=auth_scheme,
    raw_auth_credential=auth_credential,
))

if exchanged_credential:
    access_token = exchanged_credential.oauth2.access_token
    refresh_token = exchanged_credential.oauth2.refresh_token
    creds = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri=auth_scheme.flows.authorizationCode.tokenUrl,
        client_id=auth_credential.oauth2.client_id,
        client_secret=auth_credential.oauth2.client_secret,
        scopes=list(auth_scheme.flows.authorizationCode.scopes.keys()),
    )
```

#### Step 3: Initiate Authentication Request

```python
tool_context.request_credential(AuthConfig(
    auth_scheme=auth_scheme,
    raw_auth_credential=auth_credential,
))
return {'pending': True, 'message': 'Awaiting user authentication.'}
```

#### Step 4: Exchange Authorization Code

ADK automatically generates the OAuth authorization URL and presents it to the Agent Client. Once the user completes login, ADK extracts the callback URL, parses the auth code, and generates tokens. On next tool call, `tool_context.get_auth_response()` provides valid credentials.

#### Step 5: Cache Obtained Credentials

```python
tool_context.state[TOKEN_CACHE_KEY] = json.loads(creds.to_json())
print(f"DEBUG: Cached/updated tokens under key: {TOKEN_CACHE_KEY}")
```

#### Step 6: Make Authenticated API Call

```python
if not creds or not creds.valid:
    return {"status": "error", "error_message": "Cannot proceed without valid credentials."}

try:
    service = build("calendar", "v3", credentials=creds)
    api_result = service.events().list(...).execute()
    # Proceed to Step 7
except Exception as e:
    print(f"ERROR: API call failed: {e}")
    return {"status": "error", "error_message": f"API call failed: {e}"}
```

#### Step 7: Return Tool Result

```python
processed_result = [...]  # Process api_result for the LLM
return {"status": "success", "data": processed_result}
```

## Complete Implementation Example

### tools_and_agent.py

```python
import os
from google.adk.auth.auth_schemes import OpenIdConnectWithConfig
from google.adk.auth.auth_credential import AuthCredential, AuthCredentialTypes, OAuth2Auth
from google.adk.tools.openapi_tool.openapi_spec_parser.openapi_toolset import OpenAPIToolset
from google.adk.agents.llm_agent import LlmAgent

# --- Authentication Configuration ---
auth_scheme = OpenIdConnectWithConfig(
    authorization_endpoint="https://your-endpoint.okta.com/oauth2/v1/authorize",
    token_endpoint="https://your-token-endpoint.okta.com/oauth2/v1/token",
    scopes=['openid', 'profile', "email"]
)

auth_credential = AuthCredential(
    auth_type=AuthCredentialTypes.OPEN_ID_CONNECT,
    oauth2=OAuth2Auth(
        client_id="CLIENT_ID",
        client_secret="CLIENT_SECRET",
    )
)

# --- Toolset Configuration ---
with open(os.path.join(os.path.dirname(__file__), 'spec.yaml'), 'r') as f:
    spec_content = f.read()

userinfo_toolset = OpenAPIToolset(
    spec_str=spec_content,
    spec_str_type='yaml',
    auth_scheme=auth_scheme,
    auth_credential=auth_credential,
)

# --- Agent Configuration ---
root_agent = LlmAgent(
    model='gemini-2.0-flash',
    name='enterprise_assistant',
    instruction='Help user integrate with multiple enterprise systems, including retrieving user information which may require authentication.',
    tools=userinfo_toolset.get_tools(),
)
```

### agent_cli.py

```python
import asyncio
from dotenv import load_dotenv
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from .helpers import is_pending_auth_event, get_function_call_id, get_function_call_auth_config, get_user_input
from .tools_and_agent import root_agent

load_dotenv()

agent = root_agent

async def async_main():
    """Main asynchronous function orchestrating agent interaction and authentication flow."""

    # --- Step 1: Service Initialization ---
    session_service = InMemorySessionService()
    artifacts_service = InMemoryArtifactService()

    session = session_service.create_session(
        state={},
        app_name='my_app',
        user_id='user'
    )

    # --- Step 2: Initial User Query ---
    query = 'Show me my user info'
    print(f"user: {query}")

    content = types.Content(role='user', parts=[types.Part(text=query)])

    # Initialize the ADK Runner
    runner = Runner(
        app_name='my_app',
        agent=agent,
        artifact_service=artifacts_service,
        session_service=session_service,
    )

    # --- Step 3: Send Query and Handle Potential Auth Request ---
    print("\nRunning agent with initial query...")
    events_async = runner.run_async(
        session_id=session.id, user_id='user', new_message=content
    )

    auth_request_event_id, auth_config = None, None

    async for event in events_async:
        if is_pending_auth_event(event):
            print("--> Authentication required by agent.")
            auth_request_event_id = get_function_call_id(event)
            auth_config = get_function_call_auth_config(event)
            break

    if not auth_request_event_id or not auth_config:
        print("\nAuthentication not required for this query or processing finished.")
        return

    # --- Step 4: Manual Authentication Step ---
    redirect_uri = 'http://localhost:8000/dev-ui'

    auth_request_uri = (
        auth_config.exchanged_auth_credential.oauth2.auth_uri
        + f'&redirect_uri={redirect_uri}'
    )

    print("\n--- User Action Required ---")
    auth_response_uri = await get_user_input(
        f'1. Please open this URL in your browser to log in:\n   {auth_request_uri}\n\n'
        f'2. After successful login and authorization, your browser will be redirected.\n'
        f'   Copy the *entire* URL from the browser\'s address bar.\n\n'
        f'3. Paste the copied URL here and press Enter:\n\n> '
    )

    # --- Step 5: Prepare Authentication Response ---
    auth_config.exchanged_auth_credential.oauth2.auth_response_uri = auth_response_uri
    auth_config.exchanged_auth_credential.oauth2.redirect_uri = redirect_uri

    auth_content = types.Content(
        role='user',
        parts=[
            types.Part(
                function_response=types.FunctionResponse(
                    id=auth_request_event_id,
                    name='adk_request_credential',
                    response=auth_config.model_dump(),
                )
            )
        ],
    )

    # --- Step 6: Resume Execution with Authentication ---
    print("\nSubmitting authentication details back to the agent...")
    events_async = runner.run_async(
        session_id=session.id,
        user_id='user',
        new_message=auth_content,
    )

    print("\n--- Agent Response after Authentication ---")
    async for event in events_async:
        print(event)

if __name__ == '__main__':
    asyncio.run(async_main())
```

### helpers.py

```python
from google.adk.auth import AuthConfig
from google.adk.events import Event
import asyncio

async def get_user_input(prompt: str) -> str:
    """Asynchronously prompts the user for input in the console."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, input, prompt)

def is_pending_auth_event(event: Event) -> bool:
    """Checks if an ADK Event represents a request for user authentication credentials."""
    return (
        event.content
        and event.content.parts
        and event.content.parts[0]
        and event.content.parts[0].function_call
        and event.content.parts[0].function_call.name == 'adk_request_credential'
    )

def get_function_call_id(event: Event) -> str:
    """Extracts the unique ID of the function call from an ADK Event."""
    if (
        event
        and event.content
        and event.content.parts
        and event.content.parts[0]
        and event.content.parts[0].function_call
        and event.content.parts[0].function_call.id
    ):
        return event.content.parts[0].function_call.id
    raise ValueError(f'Cannot get function call id from event {event}')

def get_function_call_auth_config(event: Event) -> AuthConfig:
    """Extracts the authentication configuration from an 'adk_request_credential' event."""
    if (
        event
        and event.content
        and event.content.parts
        and event.content.parts[0]
        and event.content.parts[0].function_call
        and event.content.parts[0].function_call.args
        and event.content.parts[0].function_call.args.get('auth_config')
    ):
        return AuthConfig(
            **event.content.parts[0].function_call.args.get('auth_config')
        )
    raise ValueError(f'Cannot get auth config from event {event}')
```

### spec.yaml (OpenAPI Specification)

```yaml
openapi: 3.0.1
info:
  title: Okta User Info API
  version: 1.0.0
  description: API to retrieve user profile information based on a valid Okta OIDC Access Token.
contact:
  name: API Support
  email: support@example.com
servers:
- url: <substitute with your server name>
  description: Production Environment
paths:
  /okta-jwt-user-api:
    get:
      summary: Get Authenticated User Info
      description: Fetches profile details for the user
      operationId: getUserInfo
      tags:
      - User Profile
      security:
      - okta_oidc:
        - openid
        - email
        - profile
      responses:
        '200':
          description: Successfully retrieved user information.
          content:
            application/json:
              schema:
                type: object
                properties:
                  sub:
                    type: string
                    description: Subject identifier for the user.
                    example: "abcdefg"
                  name:
                    type: string
                    description: Full name of the user.
                    example: "Example LastName"
                  locale:
                    type: string
                    description: User's locale.
                    example: "en_US"
                  email:
                    type: string
                    format: email
                    description: User's primary email address.
                    example: "username@example.com"
                  preferred_username:
                    type: string
                    description: Preferred username of the user.
                    example: "username@example.com"
                  given_name:
                    type: string
                    description: Given name (first name) of the user.
                    example: "Example"
                  family_name:
                    type: string
                    description: Family name (last name) of the user.
                    example: "LastName"
                  zoneinfo:
                    type: string
                    description: User's timezone.
                    example: "America/Los_Angeles"
                  updated_at:
                    type: integer
                    format: int64
                    description: Timestamp when user's profile was last updated.
                    example: 1743617719
                  email_verified:
                    type: boolean
                    description: Indicates if the user's email has been verified.
                    example: true
                required:
                - sub
                - name
                - locale
                - email
                - preferred_username
                - given_name
                - family_name
                - zoneinfo
                - updated_at
                - email_verified
        '401':
          description: Unauthorized. The provided Bearer token is invalid or expired.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Error'
        '403':
          description: Forbidden. The token lacks required scopes or permissions.
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Error'
components:
  securitySchemes:
    okta_oidc:
      type: openIdConnect
      description: Authentication via Okta using OpenID Connect.
      openIdConnectUrl: https://your-endpoint.okta.com/.well-known/openid-configuration
  schemas:
    Error:
      type: object
      properties:
        code:
          type: string
          description: An error code.
        message:
          type: string
          description: A human-readable error message.
      required:
      - code
      - message
```

## Images

- ![Authentication - Part 1](https://adk.dev/assets/auth_part1.svg) - Sequence diagram showing initial auth request flow
- ![Authentication - Part 2](https://adk.dev/assets/auth_part2.svg) - Sequence diagram showing auth response and token exchange flow

## Security Warnings

"Credential storage and security risks: Storing sensitive credentials such as access tokens and especially refresh tokens directly in the session state can pose security risks depending on your session storage backend."

Avoid hardcoding secrets in production code—use environment variables or secret management systems instead.
