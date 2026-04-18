# SupportOps MCP Server

Local MCP server for the customer support agentic app. Provides customer data lookup and ticket creation tools via Streamable HTTP transport.

## Setup

```bash
cd support-ops-mcp-python
uv venv --python 3.12
uv pip install -r requirements.txt
```

## Run

```bash
uv run server.py
```

Server runs at `http://localhost:5058/mcp`.

## Tools

| Tool | Type | Description |
|------|------|-------------|
| `lookup_customer(email)` | Data access | Look up customer by email, returns account record |
| `create_ticket(ticket_type, customer_email, details)` | Business action | Create a support ticket (refund/cancellation/escalation) |
| `list_tickets()` | Data access | List all tickets created this session |

## Test with MCP Inspector

1. Start the server: `uv run server.py`
2. In another terminal: `npx -y @modelcontextprotocol/inspector`
3. In Inspector: choose Streamable HTTP, connect to `http://localhost:5058/mcp`
4. Verify tools are listed, then test:
   - `lookup_customer` with `email: alice@example.com`
   - `create_ticket` with `ticket_type: refund, customer_email: alice@example.com, details: First month refund`
   - `list_tickets` to verify the ticket was stored