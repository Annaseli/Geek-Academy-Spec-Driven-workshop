# Implementation Plan: SupportOps MCP Server

**Branch**: `002-supportops-mcp-server` | **Date**: 2026-04-18 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-supportops-mcp-server/spec.md`

## Summary

Extend the Lab 1 customer support app with a local SupportOps MCP server that provides customer data lookup and business action capabilities (ticket creation). The MCP server is a separate Python project using Streamable HTTP transport. The host app's action artifacts call MCP tools internally with fallback to Lab 1 mock functions when the server is unavailable.

## Technical Context

**Language/Version**: Python 3.12
**Primary Dependencies**:
- MCP server: `mcp` (FastMCP for server, Streamable HTTP transport)
- Host app: `agent-framework 1.0.1`, `agent-framework-openai 1.0.1`, `python-dotenv 1.2.2`, `mcp` (client)
**Storage**: In-memory only (mock customer data from JSON, tickets stored in memory)
**Testing**: MCP Inspector for server validation, manual testing via console with sample requests
**Target Platform**: macOS console application (local development)
**Project Type**: Two-project setup (MCP server + host app)
**Performance Goals**: Interactive response time
**Constraints**: MCP server and host app are separate projects; Streamable HTTP transport; stateless mode; fallback to Lab 1 behavior when MCP unavailable
**Scale/Scope**: Single-user console app, 8 mock customers, local MCP server

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

No constitution defined (placeholder only). Gate passes by default.

## Architecture

### Two-Project Setup

```
┌─────────────────────────────────┐     ┌──────────────────────────────┐
│  support-agent-python/ (host)   │     │  support-ops-mcp-python/     │
│                                 │     │  (MCP server)                │
│  main.py                        │     │                              │
│  app/                           │     │  server.py                   │
│    processor.py ─────────────── HTTP ──→ Tools:                      │
│    workflow/                     │     │   - lookup_customer(email)   │
│      action_artifacts.py ────── HTTP ──→   - create_ticket(...)      │
│      mcp_client.py (new)        │     │   - list_tickets()           │
│                                 │     │                              │
│  Falls back to mock if MCP down │     │  Data:                       │
│                                 │     │   mock_customers.json        │
└─────────────────────────────────┘     │   in-memory ticket store     │
                                        └──────────────────────────────┘
```

### Host App Pipeline (updated from Lab 1)

```
┌──────────────────────┐
│  Normalize request    │  (rule-based: same as Lab 1 + extract email from From: header)
└──────────┬───────────┘
           ↓
┌──────────────────────┐
│  MCP customer lookup  │  (NEW: call lookup_customer tool; skip if no email or MCP down)
└──────────┬───────────┘
           ↓
┌──────────────────────┐
│  Intake classifier    │  (LLM agent: now receives customer data in context)
│  agent                │
└──────────┬───────────┘
           ↓
┌──────────────────────┐
│  Policy gate          │  (rule-based: now uses real customer data for
│                       │   escalation + refund eligibility checks)
└──────────┬───────────┘
           ↓
    ┌──────┴──────────────────┬──────────────────────┐
    ↓                         ↓                      ↓
┌──────────┐    ┌─────────────────────┐   ┌──────────────────┐
│ Reply or │    │ Operational action   │   │ Escalation       │
│ clarify  │    │ artifact             │   │ artifact         │
│          │    │ → MCP create_ticket  │   │ → MCP create_ticket
│          │    │ → fallback to mock   │   │ → fallback to mock
└────┬─────┘    └──────────┬──────────┘   └────────┬─────────┘
     │                     │                       │
     └─────────────────────┴───────────────────────┘
                           ↓
              ┌─────────────────────────┐
              │ Draft customer message   │  (LLM agent: now has customer data)
              └────────────┬────────────┘
                           ↓
              ┌─────────────────────────┐
              │ Assemble result          │
              └─────────────────────────┘
```

### MCP Server Components

#### Tools Exposed

| Tool | Type | Parameters | Returns |
|------|------|------------|---------|
| `lookup_customer` | Data access | `email: str` | Customer record or not-found error |
| `create_ticket` | Business action | `ticket_type: str, customer_email: str, details: str` | Ticket with ID |
| `list_tickets` | Data access | none | All tickets created this session |

#### Data Flow

1. Server loads `mock_customers.json` at startup into an in-memory dict keyed by email
2. `lookup_customer` does a dict lookup and returns the record
3. `create_ticket` generates a sequential ticket ID, stores the ticket in an in-memory list, returns it
4. `list_tickets` returns the full in-memory ticket list

### Host App Changes (from Lab 1)

| Component | Change |
|-----------|--------|
| `processor.py` | Add email extraction + MCP customer lookup before classification |
| `workflow/mcp_client.py` | NEW — MCP client wrapper (connect, call tools, handle errors) |
| `workflow/action_artifacts.py` | Call MCP `create_ticket` instead of mock; fallback to mock if MCP unavailable |
| `workflow/policy_gate.py` | Accept optional customer data; use `contacts_last_30_days >= 3` for escalation. Refund eligibility stays in action artifacts. |
| `agents/classifier.py` | Accept optional customer data in prompt context |
| `agents/responder.py` | Accept optional customer data in prompt context for personalization |
| `workflow/normalize.py` | Add separate `extract_email()` function for `From:` header extraction (before PII masking) |
| `models.py` | Add `CustomerRecord` dataclass |

## Project Structure

### Documentation (this feature)

```text
specs/002-supportops-mcp-server/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── tasks.md
```

### Source Code — MCP Server (new project)

```text
support-ops-mcp-python/
├── server.py                    # FastMCP server with tool definitions
├── requirements.txt             # mcp dependency
└── data/
    └── mock_customers.json      # Copied from mock-data-lab2/
```

### Source Code — Host App (modified from Lab 1)

```text
support-agent-python/
├── main.py                      # No changes
├── app/
│   ├── models.py                # Extended with CustomerRecord
│   ├── processor.py             # Add email extraction + MCP lookup step
│   ├── agents/
│   │   ├── client.py            # No changes
│   │   ├── classifier.py        # Accept optional customer data in prompt
│   │   └── responder.py         # Accept optional customer data in prompt
│   └── workflow/
│       ├── normalize.py         # Add email extraction from From: header
│       ├── policy_gate.py       # Use real customer data for escalation + refund checks
│       ├── action_artifacts.py  # Call MCP create_ticket with fallback to mock
│       ├── mcp_client.py        # NEW — MCP client wrapper
│       ├── ticket_mock.py       # Unchanged (used as fallback)
│       └── assembler.py         # No changes
└── requirements.txt             # Add mcp dependency
```

**Structure Decision**: MCP server is a separate top-level project (`support-ops-mcp-python/`). Host app gains one new file (`mcp_client.py`) and modifications to existing pipeline files to integrate MCP calls with fallback.

## Complexity Tracking

No constitution violations to justify.