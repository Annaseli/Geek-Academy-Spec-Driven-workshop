# Data Model: SupportOps MCP Server

**Branch**: `002-supportops-mcp-server` | **Date**: 2026-04-18

## New Entities

### CustomerRecord (dataclass — new in host app)
Represents a customer's account data retrieved from MCP.
- `email`: str
- `name`: str
- `plan`: str (Basic, Premium)
- `signup_date`: str (YYYY-MM-DD)
- `last_charge_amount`: float
- `last_charge_date`: str (YYYY-MM-DD)
- `refunds_last_12_months`: int
- `contacts_last_30_days`: int
- `account_status`: str (active, past_due, trialing)

### SupportTicket (in-memory on MCP server)
Represents a ticket created through the MCP server.
- `id`: str (e.g., TKT-0001)
- `ticket_type`: str (refund, cancellation, escalation)
- `customer_email`: str
- `details`: str
- `created_at`: str (ISO timestamp)

## Existing Entities (from Lab 1 — changes noted)

### ClassificationResult
No structural changes. The classifier now receives optional customer data in its prompt context but the output format is the same.

### ActionContext
- `mock_ticket_id` field now contains MCP ticket IDs (e.g., TKT-0001) instead of mock IDs (MOCK-XXXXXXXX) when MCP is available.

### SupportRequestResult
No changes.

## Entity Relationships

```
Customer Message (str)
       │
       ↓ normalize + extract email
Normalized Message (str) + customer_email (str | None)
       │
       ↓ MCP lookup_customer
CustomerRecord (optional)
       │
       ↓ classify (with customer context)
ClassificationResult
       │
       ↓ policy gate (with customer data)
PolicyRoute
       │
       ↓ action artifact (MCP create_ticket or mock fallback)
ActionContext
       │
       ↓ draft response (with customer context)
       ↓ assemble
SupportRequestResult
```