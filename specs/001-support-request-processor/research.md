# Research: Customer Support Request Processor

**Branch**: `001-support-request-processor` | **Date**: 2026-04-17

## Decision 1: LLM Agent Framework

**Decision**: Use Microsoft Agent Framework (MAF) v1.0.1 for Python
**Rationale**: Required by the lab. MAF provides the `Agent` class, session management, and streaming support out of the box. The existing skeleton already uses `agent-framework` and `agent-framework-openai` packages.
**Alternatives considered**:
- Direct Azure OpenAI SDK calls — rejected because the lab requires MAF
- LangChain / other frameworks — rejected for the same reason

## Decision 2: Number of LLM Agents

**Decision**: Two LLM agents — Intake Classifier and Draft Customer Message
**Rationale**: Separation of concerns. The classifier produces structured data (intent, sentiment, urgency). The responder composes natural language. Each has different prompt engineering needs and different output formats. Keeping them separate makes debugging easier (was the classification wrong or the response wrong?).
**Alternatives considered**:
- Single agent that does everything — rejected because a single prompt would be too complex and harder to debug
- Three+ agents (separate policy lookup agent) — rejected because the handbook is small enough to include in prompts directly; a separate agent adds latency without benefit

## Decision 3: Structured Output from Classifier

**Decision**: Instruct the classifier agent to return JSON with intent, sentiment, urgency, reasoning fields. Parse the JSON in Python code.
**Rationale**: JSON output is reliable for extracting structured classification data. The policy gate and assembler need discrete values, not free text.
**Alternatives considered**:
- Enum-based extraction with regex — rejected as fragile
- Multiple sequential LLM calls (one per field) — rejected as too slow and expensive

## Decision 4: Handbook Loading Strategy

**Decision**: Load the support handbook file once at startup and include it in the system prompt of both agents.
**Rationale**: The handbook is small (~3KB), fits easily within context limits. Loading once avoids repeated file I/O. Including it in the system prompt ensures both agents always have the full policy context.
**Alternatives considered**:
- Load per-request — rejected as unnecessary overhead for a static file
- RAG/embedding search — rejected as over-engineered for a single small document

## Decision 5: PII Masking Approach

**Decision**: Use regex-based masking in the normalize step to replace emails, phone numbers with placeholders before passing to LLM agents.
**Rationale**: Simple, deterministic, no external dependencies. Sufficient for a console app with text-only input. The masked values are not needed by the LLM for classification or response — the handbook policies don't depend on customer identity.
**Alternatives considered**:
- NLP-based NER for PII detection — rejected as over-engineered for this scope
- No masking — rejected per user requirement to protect customer details

## Decision 6: Mock Ticket System

**Decision**: Implement a mock ticket creator that logs ticket details to console and returns a generated ticket ID.
**Rationale**: The architecture (from reference diagrams) includes ticket creation for refund/cancellation/escalation flows. Since Lab 1 has no MCP or external systems, we mock this with console logging. The interface will be designed so Lab 2 can replace the mock with a real MCP-based ticket system.
**Alternatives considered**:
- Skip ticket creation entirely — rejected because it's part of the reference architecture and the action_taken model expects ticket-related actions
- Write tickets to a file — rejected as unnecessary complexity; console logging is sufficient for a mock

## Decision 7: Non-English Detection

**Decision**: Use a simple heuristic — check if the message contains a high ratio of non-ASCII characters or use the LLM classifier to flag language as part of its classification.
**Rationale**: A dedicated language detection library adds a dependency for a minor edge case. The LLM classifier can detect language naturally as part of its analysis. If the classifier identifies non-English, the policy gate routes to a language barrier response.
**Alternatives considered**:
- `langdetect` or `lingua` library — rejected to minimize dependencies
- Skip detection entirely — rejected because FR-015 requires it