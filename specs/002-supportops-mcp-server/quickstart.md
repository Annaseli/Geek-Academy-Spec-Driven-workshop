# Quickstart: SupportOps MCP Server

**Branch**: `002-supportops-mcp-server` | **Date**: 2026-04-18

## Prerequisites

- Python 3.12 (via `uv`)
- `uv` package manager
- GitHub token (for LLM access via GitHub Models)
- Node.js / npx (for MCP Inspector)

## Setup — MCP Server

1. Navigate to the MCP server project:
   ```bash
   cd support-ops-mcp-python
   ```

2. Create virtual environment and install dependencies:
   ```bash
   uv venv --python 3.12
   uv pip install -r requirements.txt
   ```

3. Start the server:
   ```bash
   uv run server.py
   ```
   Server runs at `http://localhost:5058/mcp`.

## Test with MCP Inspector

1. In a separate terminal:
   ```bash
   npx -y @modelcontextprotocol/inspector
   ```

2. In Inspector:
   - Choose **Streamable HTTP** transport
   - Connect to `http://localhost:5058/mcp`
   - Verify tools are listed: `lookup_customer`, `create_ticket`, `list_tickets`
   - Test `lookup_customer` with `email: alice@example.com`
   - Test `create_ticket` with `ticket_type: refund, customer_email: alice@example.com, details: First month refund`

## Setup — Host App

1. Navigate to the host app:
   ```bash
   cd support-agent-python
   ```

2. Install updated dependencies (now includes `mcp`):
   ```bash
   uv pip install -r requirements.txt
   ```

3. Ensure `.env` has your GitHub token:
   ```
   GITHUB_TOKEN=your_token
   GITHUB_MODEL=gpt-4o-mini
   ```

## Run End-to-End

1. Start the MCP server (terminal 1):
   ```bash
   cd support-ops-mcp-python && uv run server.py
   ```

2. Start the host app (terminal 2):
   ```bash
   cd support-agent-python && uv run main.py
   ```

3. Paste a sample request (e.g., Alice's refund) and verify personalized response with MCP ticket ID.

## Test Fallback

1. Stop the MCP server (Ctrl+C in terminal 1)
2. Send a request in the host app
3. Verify it still works using Lab 1 fallback (mock tickets, no customer data)