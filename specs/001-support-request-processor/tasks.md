# Tasks: Customer Support Request Processor

**Input**: Design documents from `/specs/001-support-request-processor/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, quickstart.md

**Tests**: No automated tests requested. Manual testing via console with sample requests.

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup

**Purpose**: Project structure and shared infrastructure

- [ ] T001 Create `support-agent-python/app/agents/` package with `__init__.py`
- [ ] T002 [P] Create `support-agent-python/app/workflow/` package with `__init__.py`
- [ ] T003 [P] Create shared LLM client factory in `support-agent-python/app/agents/client.py` (reads Azure OpenAI credentials from env, returns `OpenAIChatCompletionClient`)
- [ ] T004 Load support handbook from `support-agent-python/data/support_handbook.md` at startup and make it available to agents (add handbook loading to `support-agent-python/app/agents/client.py` or a shared config)
- [ ] T005 Add new internal data models (`ClassificationResult`, `PolicyRoute`, `ActionContext`) to `support-agent-python/app/models.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Pipeline components that all user stories depend on. Includes baked-in constraints: policy grounding (all agent instructions reference handbook only) and structured output (assembler populates all SupportRequestResult fields from real data).

**CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Implement normalize request function in `support-agent-python/app/workflow/normalize.py` (strip whitespace, reject empty messages per FR-014, mask PII with regex)
- [ ] T007 [P] Implement Intake Classifier Agent in `support-agent-python/app/agents/classifier.py` (MAF Agent that takes customer message + handbook, returns JSON with intent, sentiment, urgency, reasoning, needs_clarification, is_multi_intent, detected_language). Instructions must include: classify based on handbook categories only, never invent categories or policies.
- [ ] T008 Implement policy gate routing function in `support-agent-python/app/workflow/policy_gate.py` (takes ClassificationResult, returns PolicyRoute based on escalation criteria from FR-008 and intent)
- [ ] T009 Implement Draft Customer Message Agent in `support-agent-python/app/agents/responder.py` (MAF Agent that takes customer message + classification + action context + handbook, returns customer-facing response text). Instructions must include: follow handbook tone, never fabricate policies, only reference handbook content.
- [ ] T010 Implement result assembler in `support-agent-python/app/workflow/assembler.py` (combines ClassificationResult + ActionContext + response text into SupportRequestResult — all fields from real pipeline data, including meaningful recommended_next_action based on action_taken)
- [ ] T011 [P] Implement mock ticket creator in `support-agent-python/app/workflow/ticket_mock.py` (logs ticket details to console, returns generated ticket ID)

**Checkpoint**: All pipeline components exist with policy grounding and structured output baked in. Ready for user story integration.

---

## Phase 3: User Story 1 — Classify and Respond to Clear Requests (Priority: P1) MVP

**Goal**: Customer sends a clear message (refund, cancellation, question), receives a single relevant policy-grounded response.

**Independent Test**: Paste sample request #1 (Alice's first-month refund) into console, verify response identifies Refund intent, applies first-month refund policy, gives clear human answer.

### Implementation for User Story 1

- [ ] T012 [US1] Implement reply action artifact in `support-agent-python/app/workflow/action_artifacts.py` — build `ActionContext` for Question/Complaint intents with `action_taken=ReplySent` and relevant policy notes from handbook
- [ ] T013 [US1] Implement refund action artifact in `support-agent-python/app/workflow/action_artifacts.py` — build `ActionContext` with `action_taken=RefundTicketCreated`, refund policy context, and mock ticket creation
- [ ] T014 [US1] Implement cancellation action artifact in `support-agent-python/app/workflow/action_artifacts.py` — build `ActionContext` with `action_taken=CancellationTicketCreated`, cancellation policy context, and mock ticket creation
- [ ] T015 [US1] Wire the full pipeline in `support-agent-python/app/processor.py` — replace placeholder with: normalize → classify → policy gate → action artifact → draft response → assemble result
- [ ] T016 [US1] Remove old placeholder `support-agent-python/app/agent.py` (replaced by `agents/` package)
- [ ] T017 [US1] Manual test with sample requests #1 (refund), #4 (cancellation question), #5 (API access question) — verify correct intent classification, policy-grounded responses, and complete structured output

**Checkpoint**: Clear support requests work end-to-end. MVP functional.

---

## Phase 4: User Story 2 — Escalate Cases Requiring Human Attention (Priority: P2)

**Goal**: Messages matching escalation criteria are flagged and routed to escalation path with appropriate customer response.

**Independent Test**: Paste sample request #7 (Thomas asking for a manager) into console, verify action is EscalatedToHuman with timeframe mentioned.

### Implementation for User Story 2

- [ ] T018 [US2] Implement escalation artifact in `support-agent-python/app/workflow/action_artifacts.py` — build `ActionContext` for escalation with `action_taken=EscalatedToHuman`, escalation reason, timeframe (~4 business hours), and mock ticket creation
- [ ] T019 [US2] Update policy gate in `support-agent-python/app/workflow/policy_gate.py` to detect all escalation triggers: manager request, billing >$100, legal/chargeback language, abusive tone, prior conversation references, no matching handbook policy
- [ ] T020 [US2] Update responder instructions in `support-agent-python/app/agents/responder.py` to handle escalation context — confirm escalation, mention senior team, give general timeframe per FR-018
- [ ] T021 [US2] Manual test with sample requests #6 (Rachel, angry third-time), #7 (Thomas, manager request) — verify escalation action and appropriate response

**Checkpoint**: Escalation cases correctly identified and handled.

---

## Phase 5: User Story 3 — Handle Ambiguous or Vague Messages (Priority: P3)

**Goal**: Vague or ambiguous messages get either a clarification request or a best-effort response addressing the most likely intent.

**Independent Test**: Paste sample request #3 (Sam, "charged twice?") into console, verify system asks for specific missing details rather than guessing.

### Implementation for User Story 3

- [ ] T022 [US3] Update classifier instructions in `support-agent-python/app/agents/classifier.py` to set `needs_clarification=true` and `is_multi_intent=true` when applicable
- [ ] T023 [US3] Implement clarification action artifact in `support-agent-python/app/workflow/action_artifacts.py` — build `ActionContext` with `action_taken=ClarificationRequested` when classifier flags needs_clarification
- [ ] T024 [US3] Update responder instructions in `support-agent-python/app/agents/responder.py` to handle clarification context — ask for specific missing details, handle venting/no-clear-ask per FR-012
- [ ] T025 [US3] Manual test with sample requests #2 (Jordan, ambiguous), #3 (Sam, missing info), #8 (Priya, venting) — verify clarification or empathetic response

**Checkpoint**: Ambiguous and vague messages handled gracefully.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Edge cases and improvements that span multiple stories

- [ ] T026 [P] Add non-English language detection and response in `support-agent-python/app/workflow/normalize.py` per FR-015 (integrate with classifier's detected_language field)
- [ ] T027 [P] Handle multi-intent messages in responder per FR-013 — address primary intent, acknowledge others
- [ ] T028 Handle prior conversation references in policy gate — detect "as I said last time" patterns and route to escalation per FR-017
- [ ] T029 Manual test with policy-grounding edge cases: "Can I pause?", "refund 6 months forgot to cancel", "API access on Basic as exception" — verify handbook-accurate responses
- [ ] T030 End-to-end test with all 8 sample requests — verify correct classification, policy-grounded responses, appropriate actions, and complete structured output for every scenario
- [ ] T031 Remove the placeholder warning line from `support-agent-python/main.py` (line 48: "[Placeholder run — see SupportRequestProcessor.process...]")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3, P1)**: Depends on Foundational
- **US2 (Phase 4, P2)**: Depends on Foundational, benefits from US1 being done first
- **US3 (Phase 5, P3)**: Depends on Foundational, benefits from US1 being done first
- **Polish (Phase 6)**: Depends on all user stories complete

### User Story Dependencies

- **US1 (P1)**: Independent — first story to implement
- **US2 (P2)**: Can start after Foundational, but recommended after US1 (shared pipeline proven)
- **US3 (P3)**: Can start after Foundational, but recommended after US1 (shared pipeline proven)

### Within Each User Story

- Action artifacts before pipeline wiring
- Pipeline wiring before manual testing
- Manual testing validates the story is complete

### Parallel Opportunities

- T001, T002 can run in parallel (separate directories)
- T003, T004, T005 can run in parallel after T001/T002 (different files)
- T006, T007, T011 can run in parallel (different files)
- T012, T013, T014 can run in parallel (same file but independent functions)
- T018, T019, T020 can run in parallel (different files)
- T022, T023, T024 can run in parallel (different files)
- T026, T027 can run in parallel (different files)
- US2 and US3 can start in parallel after US1 is complete

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T005)
2. Complete Phase 2: Foundational (T006-T011)
3. Complete Phase 3: User Story 1 (T012-T017)
4. **STOP and VALIDATE**: Test with sample requests #1, #4, #5
5. MVP is functional — clear requests classified and answered correctly

### Incremental Delivery

1. Setup + Foundational → Pipeline infrastructure ready (with constraints baked in)
2. Add US1 (P1) → Clear requests work → MVP
3. Add US2 (P2) → Escalation works → More robust
4. Add US3 (P3) → Ambiguous messages handled → Full coverage
5. Polish → Edge cases, constraint verification, cleanup → Complete

---

## Notes

- Policy grounding and structured output are **constraints baked into Foundational phase**, not separate user stories
- No automated tests — manual testing with sample requests from `data/sample_requests.md`
- Mock ticket system in `ticket_mock.py` designed for Lab 2 replacement with MCP
- Support handbook loaded once at startup, included in agent system prompts
- All LLM agents use MAF `Agent` class with `OpenAIChatCompletionClient`
- Priority order respected: P1 (US1) → P2 (US2) → P3 (US3)