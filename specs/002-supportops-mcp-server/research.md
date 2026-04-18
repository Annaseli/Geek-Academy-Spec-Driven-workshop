# Research: SupportOps MCP Server

**Branch**: `002-supportops-mcp-server` | **Date**: 2026-04-18

## Decision 1: MCP Server Framework

**Decision**: Use the `mcp` Python package with `FastMCP` class.
**Rationale**: Official MCP SDK for Python. `FastMCP` provides a decorator-based API (`@mcp.tool()`) for defining tools, with built-in Streamable HTTP transport support.
**Alternatives considered**:
- Build raw HTTP server with Flask/FastAPI — rejected; reinvents what the SDK already provides
- Use stdio transport — rejected; Streamable HTTP is recommended by the lab for independent testing

## Decision 2: Transport Mode

**Decision**: Streamable HTTP with stateless mode (`stateless_http=True`).
**Rationale**: All our tools are simple request/response (lookup, create ticket). No need for sessions, sampling, or elicitation. Stateless mode is simpler and the lab recommends it for this use case.
**Alternatives considered**:
- Stateful Streamable HTTP — rejected; unnecessary complexity for request/response tools
- WebSocket transport — rejected; overkill for local development

## Decision 3: Host App MCP Client Approach

**Decision**: Use the raw MCP Python client (`mcp.client.streamable_http`) in a wrapper module (`mcp_client.py`), called from action artifacts.
**Rationale**: The user chose option C (action artifacts call MCP internally with fallback to mock). This keeps the Lab 1 pipeline structure intact and only changes the "last mile" of ticket creation. A thin wrapper handles connection management and error handling.
**Alternatives considered**:
- MAF `MCPStreamableHTTPTool` giving agents direct tool access — rejected; changes the pipeline architecture and makes fallback harder to implement
- Direct MCP client calls in processor.py — rejected; breaks the action artifact abstraction

## Decision 4: Customer Data Integration Point

**Decision**: Extract email in normalize step, call MCP lookup in processor.py before classification, pass customer data through the pipeline.
**Rationale**: Customer data is needed by the classifier (for context), policy gate (for rules), responder (for personalization), and action artifacts (for ticket details). Fetching it once early and passing it through is simpler than multiple MCP calls.
**Alternatives considered**:
- Let each component call MCP independently — rejected; redundant network calls
- Let the LLM agent call MCP via tool use — rejected; doesn't match the chosen pipeline architecture

## Decision 5: Fallback Strategy

**Decision**: Each MCP call is wrapped in try/except. On failure, log a warning and use Lab 1 behavior (no customer data, mock ticket functions).
**Rationale**: The user explicitly chose fallback to mock functions. This ensures the app never crashes due to MCP issues and always produces a response.
**Alternatives considered**:
- Fail fast on MCP errors — rejected; bad user experience
- Retry with backoff — rejected; overkill for local development workshop