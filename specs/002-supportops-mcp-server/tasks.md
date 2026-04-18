# Tasks: SupportOps MCP Server

**Input**: Design documents from `/specs/002-supportops-mcp-server/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, quickstart.md

**Tests**: No automated tests. MCP Inspector for server validation, manual testing via console with sample requests.

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup

**Purpose**: Create MCP server project and prepare host app for MCP integration

- [x] T001 Create `support-ops-mcp-python/` directory with `requirements.txt` containing `mcp` dependency
- [x] T002 [P] Copy `mock-data-lab2/mock_customers.json` to `support-ops-mcp-python/data/mock_customers.json`
- [x] T003 [P] Add `CustomerRecord` dataclass to `support-agent-python/app/models.py`
- [x] T004 [P] Add `mcp` dependency to `support-agent-python/requirements.txt`
- [x] T005 Add `extract_email(message: str) -> str | None` function to `support-agent-python/app/workflow/normalize.py` that extracts the customer email from the `From:` header before PII masking. Keep it separate from the `normalize()` function — processor.py calls `extract_email` first, then `normalize`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: MCP server with tools, and MCP client wrapper in host app

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T006 Implement MCP server in `support-ops-mcp-python/server.py` using FastMCP with Streamable HTTP transport (`stateless_http=True`, port 5058). Load customer data from `data/mock_customers.json` at startup. Define three tools: `lookup_customer(email)`, `create_ticket(ticket_type, customer_email, details)`, `list_tickets()`
- [x] T007 Implement MCP client wrapper in `support-agent-python/app/workflow/mcp_client.py` — async functions to connect to `http://localhost:5058/mcp`, call `lookup_customer`, call `create_ticket`, and handle connection errors gracefully (return None on failure)

**Checkpoint**: MCP server can be started and tested with MCP Inspector. MCP client wrapper can call tools.

---

## Phase 3: User Story 1 — Look Up Customer Data to Personalize Responses (Priority: P1)

**Goal**: Agent looks up customer by email from MCP, passes customer data to classifier and responder for personalized responses.

**Independent Test**: Send Alice's refund request (#1), verify response references her Premium plan, March 30 signup, $49.99 charge.

### Implementation for User Story 1

- [x] T008 [US1] Update `support-agent-python/app/processor.py` — after normalize, extract email, call MCP `lookup_customer`, pass `CustomerRecord` (or None) through the pipeline to classify, policy gate, action artifacts, and responder
- [x] T009 [US1] Update `support-agent-python/app/agents/classifier.py` — accept optional `CustomerRecord`, include customer data in the prompt context when available (plan, signup date, charge info, contact count)
- [x] T010 [US1] Update `support-agent-python/app/agents/responder.py` — accept optional `CustomerRecord`, include customer data in the prompt context for personalized responses (use customer name from MCP record instead of raw message)
- [x] T011 [US1] Update `support-agent-python/app/workflow/policy_gate.py` — accept optional `CustomerRecord`, use `contacts_last_30_days >= 3` for escalation. Refund eligibility (refunds_last_12_months, signup within 30 calendar days) is checked in action artifacts, not here
- [x] T012 [US1] Test with MCP Inspector: verify `lookup_customer` returns correct data for all 8 sample emails
- [x] T013 [US1] Manual test: start MCP server + host app, send Alice's refund request (#1), verify personalized response referencing her actual account details

**Checkpoint**: Customer data flows through the pipeline. Responses are personalized.

---

## Phase 4: User Story 2 — Take Concrete Business Actions Through MCP (Priority: P1)

**Goal**: Action artifacts call MCP `create_ticket` instead of mock functions, with fallback to mock if MCP is unavailable.

**Independent Test**: Send Alice's refund request, verify a ticket is created via MCP (not mock), ticket ID appears in output.

### Implementation for User Story 2

- [x] T014 [US2] Update `support-agent-python/app/workflow/action_artifacts.py` — refund artifact checks eligibility using customer data (signup within 30 calendar days, refunds_last_12_months < 1) before creating ticket. All artifacts (refund, cancellation, escalation) call MCP `create_ticket` via `mcp_client.py`. On MCP failure, fall back to `ticket_mock.py`. Pass `CustomerRecord` to include customer details in ticket.
- [x] T015 [US2] Test with MCP Inspector: call `create_ticket` with refund, cancellation, and escalation types (3 tickets total); then call `list_tickets` to verify all 3 tickets are returned
- [x] T016 [US2] Manual test with MCP running: send Alice's refund (#1), Thomas's escalation (#7), Meera's cancellation question (#4) — verify MCP ticket IDs (TKT-XXXX format) in output
- [x] T017 [US2] Manual test with MCP stopped: send Alice's refund (#1) — verify fallback to mock ticket (MOCK-XXXXXXXX format), no crash

**Checkpoint**: Business actions go through MCP with graceful fallback.

---

## Phase 5: User Story 3 — MCP Server Runs and Is Testable Independently (Priority: P2)

**Goal**: MCP server can be started, tested with MCP Inspector, and validated independently.

**Independent Test**: Start server, connect Inspector, call each tool successfully.

### Implementation for User Story 3

- [x] T018 [US3] Create `support-ops-mcp-python/README.md` with setup, run, and MCP Inspector testing instructions
- [x] T019 [US3] Full MCP Inspector validation: start server, connect Inspector to `http://localhost:5058/mcp`, verify all 3 tools are listed, call `lookup_customer("alice@example.com")`, call `create_ticket("refund", "alice@example.com", "First month refund")`, call `list_tickets()` — all return correct results

**Checkpoint**: MCP server is independently runnable and testable.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Edge cases, fallback verification, full end-to-end validation

- [ ] T020 [P] Verify email-not-found handling: send a request with an unknown email — verify agent proceeds without customer data (Lab 1 fallback)
- [ ] T021 [P] Verify MCP error handling: send a request with the MCP server stopped — verify graceful fallback, no crash, Lab 1 behavior
- [ ] T022 End-to-end test with all 8 sample requests (MCP running) — verify correct personalized responses, MCP ticket IDs, policy-grounded answers
- [ ] T023 Verify Lab 1 constraint: all 8 sample requests still produce correct results compared to Lab 1 behavior (no regressions)
- [ ] T024 Install dependencies in both projects and verify clean startup: `cd support-ops-mcp-python && uv venv --python 3.12 && uv pip install -r requirements.txt && uv run server.py` (in one terminal), `cd support-agent-python && uv pip install -r requirements.txt && uv run main.py` (in another)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3, P1)**: Depends on Foundational
- **US2 (Phase 4, P1)**: Depends on Foundational + US1 (needs customer data flowing through pipeline)
- **US3 (Phase 5, P2)**: Depends on Foundational only (server testing is independent)
- **Polish (Phase 6)**: Depends on US1 + US2 complete

### User Story Dependencies

- **US1 (P1)**: Independent — first to implement after foundational
- **US2 (P1)**: Depends on US1 (needs customer data in action artifacts)
- **US3 (P2)**: Independent of US1/US2 (server-side only), can start after foundational

### Parallel Opportunities

- T001, T002, T003, T004 can run in parallel (different projects/files)
- T009, T010, T011 can run in parallel (different files in host app)
- T020, T021 can run in parallel (independent test scenarios)
- US3 can start in parallel with US1 (server testing vs host integration)

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1: Setup (T001-T005)
2. Complete Phase 2: Foundational (T006-T007)
3. Complete Phase 3: User Story 1 (T008-T013)
4. **STOP and VALIDATE**: MCP server returns customer data, responses are personalized

### Incremental Delivery

1. Setup + Foundational → MCP server running with tools, client wrapper ready
2. Add US1 (P1) → Customer data in pipeline → Personalized responses
3. Add US2 (P1) → MCP ticket creation → Real business actions
4. Add US3 (P2) → Independent testing validated → Developer documentation
5. Polish → Edge cases, fallback, full regression → Complete

---

## Notes

- MCP server is a separate project in `support-ops-mcp-python/`
- Host app uses raw MCP client (not MAF MCPStreamableHTTPTool) in action artifacts
- Fallback to Lab 1 mock functions when MCP is unavailable
- Email extraction happens in normalize step BEFORE PII masking — extracted email used for MCP lookup, masked text sent to LLM
- Customer name for personalization comes from MCP record, not raw message
- Priority order: US1 (P1) → US2 (P1) → US3 (P2)