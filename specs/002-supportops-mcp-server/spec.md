# Feature Specification: SupportOps MCP Server

**Feature Branch**: `002-supportops-mcp-server`
**Created**: 2026-04-18
**Status**: Draft
**Input**: User description: "Extend the Lab 1 customer support app with a local SupportOps MCP server that gives the agent data access (customer lookup by email) and business action capabilities (create support tickets, record refund requests, open escalations). The MCP server runs as a separate Streamable HTTP service on localhost, uses mock customer data from mock-data-lab2/mock_customers.json, and is tested with MCP Inspector before integration. The host app calls MCP tools instead of using mock functions, enabling personalized responses based on real customer data and concrete business actions instead of text-only output."

## Clarifications

### Session 2026-04-18

- Q: How should the system extract customer email for lookup? → A: Extract from `From:` header if present; if missing, proceed without customer data (Lab 1 fallback).
- Q: Should the MCP server keep tickets in memory for querying? → A: Yes, keep an in-memory list of all tickets created during the server's lifetime, queryable/listable.
- Q: Should the policy gate use customer data for refund eligibility too? → A: Yes, policy gate uses customer data for both escalation AND refund eligibility (deterministic rules).
- Q: Where should the MCP server project live? → A: New top-level directory `support-ops-mcp-python/` alongside `support-agent-python/`.
- Q: How should the host app call MCP tools? → A: Action artifacts call MCP tools internally, with fallback to mock functions if MCP is unavailable.

## User Scenarios & Testing

### User Story 1 - Look Up Customer Data to Personalize Responses (Priority: P1)

As a customer, when I contact support, the agent now knows who I am — my plan, signup date, charge history, and contact frequency — so the response is personalized to my actual situation instead of generic.

**Why this priority**: Without customer data, the agent cannot apply policy rules that depend on account history (e.g., "within first 30 days", "already had a refund this year", "3+ contacts this month"). This is the foundational capability that makes all other improvements possible.

**Independent Test**: Send Alice's refund request (sample #1) and verify the response references her actual Premium plan, her March 30 signup date, and her $49.99 charge — not generic information.

**Acceptance Scenarios**:

1. **Given** I'm Alice with a Premium plan signed up on March 30, **When** I ask for a refund, **Then** I receive a response that references my specific plan and signup date and confirms I'm within the first-month refund window.
2. **Given** I'm a customer whose email is not found in the system, **When** I contact support, **Then** the agent still provides a helpful response based on the message content alone, without crashing or refusing to respond.
3. **Given** I'm Rachel with 3 contacts in the last 30 days and a $149 charge, **When** I write about a billing issue, **Then** the agent recognizes my repeated contact history and higher charge amount when deciding how to handle my case.

---

### User Story 2 - Take Concrete Business Actions Through MCP (Priority: P1)

As a support team, when the agent decides to create a refund ticket, cancellation ticket, or escalation, it now records that action through the MCP server as a real business operation instead of just printing a mock log line.

**Why this priority**: Equal to P1 because the whole point of Lab 2 is replacing text-only output with real actions. Without this, the MCP server has no purpose.

**Independent Test**: Send Alice's refund request and verify that a refund ticket is created through the MCP server with her customer details, and the ticket ID appears in the structured output.

**Acceptance Scenarios**:

1. **Given** I'm Alice and I'm eligible for a first-month refund, **When** I ask for my $49.99 back, **Then** I receive a response that includes a real ticket ID confirming my refund is being processed.
2. **Given** I want to cancel my plan, **When** I send my cancellation request, **Then** I receive a response with a ticket ID confirming my cancellation has been recorded.
3. **Given** I'm Rachel and I've contacted support 3 times about the same billing issue, **When** I write again, **Then** I receive a response confirming my case has been escalated, with a ticket ID for tracking.

---

### User Story 3 - MCP Server Runs and Is Testable Independently (Priority: P2)

As a developer, I can start the MCP server on its own, connect to it with MCP Inspector, and test each tool individually — without needing the support agent running.

**Why this priority**: Independent testability ensures the MCP server works correctly before integration, making debugging easier and validating the server contract.

**Independent Test**: Start the MCP server, connect MCP Inspector to it, call the customer lookup tool with a known email, and verify the correct customer data is returned.

**Acceptance Scenarios**:

1. **Given** I've started the MCP server, **When** I open MCP Inspector and connect to it, **Then** I see all available tools listed with their descriptions and parameter schemas.
2. **Given** I'm connected to the MCP server in Inspector, **When** I call customer lookup with "alice@example.com", **Then** I see Alice's full record — Premium plan, March 30 signup, $49.99 charge, etc.
3. **Given** I'm connected to the MCP server in Inspector, **When** I call the ticket creation tool with a refund request, **Then** I get back a confirmation with a ticket ID.

---

### Cross-Cutting Constraints

These constraints carry over from Lab 1 and continue to apply.

#### Constraint: Policy-Grounded Responses Only

Every response must be grounded in the support handbook. The agent must never fabricate policies. Now with customer data available, policy rules that depend on account history (refund eligibility, contact frequency) can be evaluated with real data instead of assumptions.

#### Constraint: Structured Classification Output

Every processed message must return a complete structured result with all fields populated from real logic.

#### Constraint: Preserve Lab 1 Experience

The customer-facing support experience must remain the same or improve. Adding MCP must not break any Lab 1 functionality — the same sample requests should still produce correct, policy-grounded responses.

---

### Edge Cases

- **Customer email not found in MCP data**: Agent falls back to Lab 1 behavior — responds based on message content alone without customer-specific data.
- **MCP server is down or unreachable**: Agent should handle the connection failure gracefully and fall back to Lab 1 behavior rather than crashing.
- **MCP tool returns an error**: Agent handles the error and provides a reasonable response to the customer rather than exposing internal errors.
- **Customer data is incomplete** (e.g., missing fields in the JSON): Agent works with whatever data is available and does not crash on missing fields.

## Requirements

### Functional Requirements

- **FR-001**: The MCP server MUST expose a customer lookup tool that accepts a customer email and returns the matching customer record (plan, signup date, charges, refund history, contact count, account status).
- **FR-002**: The MCP server MUST expose a ticket creation tool that accepts ticket type (refund, cancellation, escalation), customer email, and details, and returns a ticket ID.
- **FR-003**: The MCP server MUST load customer data from the provided mock data file and serve it through the customer lookup tool.
- **FR-004**: The MCP server MUST run as a separate service that can be started, stopped, and tested independently from the host app.
- **FR-005**: The host app MUST extract the customer email from the `From:` header of the message. If no `From:` header is present, the host app MUST proceed without customer data using Lab 1 fallback behavior.
- **FR-006**: The host app MUST call the MCP customer lookup tool to retrieve customer data before classifying and responding to a support request.
- **FR-007**: The host app's action artifacts MUST call MCP ticket creation tools instead of local mock functions. If the MCP server is unavailable, action artifacts MUST fall back to local mock functions.
- **FR-008**: When customer data is available, the host app MUST pass it to the classifier and responder agents so responses are personalized to the customer's actual situation.
- **FR-009**: When customer data is available, the policy gate MUST use real account data to evaluate escalation criteria (contacts_last_30_days >= 3). Refund eligibility (refunds_last_12_months, signup_date within 30 calendar days) MUST be checked in the action artifact, not the policy gate — the policy gate only routes by intent, the action artifact decides approval or denial based on customer data and handbook rules.
- **FR-010**: When the MCP server is unreachable or returns an error, the host app MUST fall back to Lab 1 behavior (process without customer data, use mock ticket functions) rather than crashing.
- **FR-011**: The MCP server MUST store all created tickets in memory during its lifetime, allowing them to be listed or queried.
- **FR-012**: The MCP server MUST be verifiable through MCP Inspector before integration with the host app.

### Key Entities

- **Customer Record**: The data returned by the customer lookup tool — email, name, plan, signup date, last charge amount/date, refund count in last 12 months, contacts in last 30 days, account status.
- **Support Ticket**: The record created by the ticket creation tool — ticket ID, type (refund/cancellation/escalation), customer email, details, timestamp.
- **MCP Tool**: A capability exposed by the MCP server that the host app can call — either data-access (lookup) or business-action (ticket creation).

## Success Criteria

### Measurable Outcomes

- **SC-001**: Customer lookup returns correct data for all 8 sample customer emails when tested through MCP Inspector.
- **SC-002**: Ticket creation returns a valid ticket ID for all three ticket types (refund, cancellation, escalation) when tested through MCP Inspector.
- **SC-003**: When processing sample request #1 (Alice's refund), the response references her specific account details (Premium plan, March 30 signup).
- **SC-004**: When the MCP server is stopped, the host app continues to process requests using Lab 1 fallback behavior without crashing.
- **SC-005**: All 8 sample requests from Lab 1 continue to produce correct, policy-grounded responses after MCP integration.

## Out of Scope (Lab 2)

- Persistent storage — tickets are stored in memory only, lost when the server restarts.
- Authentication or authorization for the MCP server — it runs locally for workshop purposes.
- Advanced MCP features like sampling or elicitation (listed as optional stretch tasks in the lab).
- Multiple MCP servers — we build one combined SupportOps server.

## Assumptions

- The MCP server lives in a new top-level directory `support-ops-mcp-python/`, separate from the host app.
- The MCP server uses mock data from `mock-data-lab2/mock_customers.json` loaded at startup.
- The MCP server runs on `http://localhost:5058/mcp` using Streamable HTTP transport with stateless mode.
- The host app (Lab 1 console app in `support-agent-python/`) is the MCP client that calls tools on the server.
- Customer email is extracted from the `From:` header. If absent, the system proceeds without customer data.
- The existing Lab 1 pipeline (normalize → classify → policy gate → action artifact → draft response → assemble) remains the same structure. Action artifacts call MCP tools internally, with fallback to mock functions if MCP is unavailable.
- MCP Inspector is available via `npx -y @modelcontextprotocol/inspector` for independent testing.