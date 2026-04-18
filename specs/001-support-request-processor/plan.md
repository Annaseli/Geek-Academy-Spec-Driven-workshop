# Implementation Plan: Customer Support Request Processor

**Branch**: `001-support-request-processor` | **Date**: 2026-04-17 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-support-request-processor/spec.md`

## Summary

Build a multi-agent customer support processor using Microsoft Agent Framework (MAF) that classifies incoming customer messages by intent, sentiment, and urgency, routes them through a policy gate, and generates policy-grounded responses using the local support handbook. The architecture follows a sequential pipeline: normalize → classify → route → act → draft response → assemble result.

## Technical Context

**Language/Version**: Python 3.12
**Primary Dependencies**: agent-framework 1.0.1, agent-framework-openai 1.0.1, python-dotenv 1.2.2
**Storage**: N/A (no persistence, no MCP, no external storage)
**Testing**: Manual testing via console with sample requests from `data/sample_requests.md`
**Target Platform**: macOS console application (local development)
**Project Type**: Console application (agentic workflow)
**Performance Goals**: Interactive response time — response within seconds per message
**Constraints**: Must use MAF with Azure OpenAI via Foundry; all policy responses grounded in local `data/support_handbook.md`; no external API calls beyond the LLM
**Scale/Scope**: Single-user console app processing one message at a time

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

No constitution defined (placeholder only). Gate passes by default.

## Architecture

Based on the reference architecture diagrams, the workflow follows this pipeline:

```
┌──────────────────────┐
│  Normalize request    │  (rule-based: validate, mask PII, detect language)
└──────────┬───────────┘
           ↓
┌──────────────────────┐
│  Intake classifier    │  (LLM agent: intent, sentiment, urgency, reasoning)
│  agent                │
└──────────┬───────────┘
           ↓
┌──────────────────────┐
│  Policy gate          │  (rule-based: route by intent + escalation criteria)
└──────────┬───────────┘
           ↓
    ┌──────┴──────────────────┬──────────────────────┐
    ↓                         ↓                      ↓
┌──────────┐    ┌─────────────────────┐   ┌──────────────────┐
│ Reply or │    │ Operational action   │   │ Escalation       │
│ clarify  │    │ artifact (rule-based)│   │ artifact         │
│          │    │ + mock ticket create │   │ + mock ticket    │
└────┬─────┘    └──────────┬──────────┘   └────────┬─────────┘
     │                     │                       │
     └─────────────────────┴───────────────────────┘
                           ↓
              ┌─────────────────────────┐
              │ Draft customer message   │  (LLM agent: compose response)
              └────────────┬────────────┘
                           ↓
              ┌─────────────────────────┐
              │ Assemble result          │  (rule-based: build SupportRequestResult)
              └─────────────────────────┘
```

### Component Details

#### 1. Normalize Request (rule-based function)
- Strip leading/trailing whitespace
- Reject empty messages (FR-014) → return friendly error
- Detect non-English text using a simple heuristic (FR-015) → return language barrier response (fully handled here, not deferred to classifier)
- Mask customer PII (email addresses, phone numbers, names) before passing to LLM agents
- Pass clean message to classifier

#### 2. Intake Classifier Agent (LLM agent)
- **Type**: MAF `Agent` with structured output instructions
- **Input**: Normalized customer message + support handbook context
- **Output**: JSON with intent, sentiment, urgency, and reasoning
- **Instructions**: Classify based on the handbook's categories; reference specific handbook sections in reasoning

#### 3. Policy Gate (rule-based function)
- Check escalation criteria from FR-008:
  - Explicit manager/supervisor request → Escalation path
  - Billing dispute over $100 → Escalation path
  - Legal/chargeback language → Escalation path
  - Abusive tone (Angry sentiment + High urgency, with profanity/threats/personal insults) → Escalation path
  - References prior conversations → Escalation path
  - Situation not in handbook → Escalation path
- Check intent:
  - Refund → Refund/cancellation action path
  - Cancellation → Refund/cancellation action path
  - Question/Complaint/Unclear → Reply or clarification path

#### 4a. Reply/Clarification Path
- Policy gate routes here for Question, Complaint, Unclear intents (non-escalation)
- Passes classification context to Draft Customer Message agent
- The agent decides whether to draft a direct reply or a clarification request based on the classification and available detail

#### 4b. Operational Action Artifact (rule-based)
- For Refund: set action to `RefundTicketCreated`, build refund context from handbook rules
- For Cancellation: set action to `CancellationTicketCreated`, build cancellation context from handbook
- Create a mock support ticket (log ticket ID and details to console; to be replaced with real ticket system / MCP in Lab 2)
- Pass action context to Draft Customer Message agent

#### 4c. Escalation Artifact (rule-based)
- Set action to `EscalatedToHuman`
- Build escalation context: why escalated, which criteria matched
- Include general timeframe (~4 business hours per handbook)
- Create a mock escalation ticket (log to console; to be replaced with real system in Lab 2)
- Pass escalation context to Draft Customer Message agent

#### 5. Draft Customer Message (LLM agent)
- **Type**: MAF `Agent`
- **Input**: Customer message + classification + action context + handbook
- **Output**: Customer-facing response text
- **Responsibilities** (distinct from Classifier):
  - The Classifier (step 2) reads the handbook to **classify** — it outputs structured data (intent, sentiment, urgency, reasoning)
  - This agent reads the handbook to **write the response** — it applies tone guidelines, references correct policies, and composes the actual text the customer reads
- **Instructions**: Follow handbook tone guidelines (short, human, acknowledge before answering); never fabricate policies; for multi-intent messages, address primary intent and acknowledge others (FR-013); for clarification requests, ask for the specific missing details; for escalations, confirm escalation and give general timeframe

#### 6. Assemble Result (rule-based function)
- Combine all outputs into `SupportRequestResult`:
  - intent, sentiment, urgency from classifier
  - reasoning from classifier + policy gate
  - action_taken from policy gate / action artifact
  - customer_facing_response from Draft Customer Message agent
  - recommended_next_action from action context

### Agents Summary

| Agent | Type | Purpose |
|-------|------|---------|
| Intake Classifier | LLM (MAF Agent) | Classify intent, sentiment, urgency with reasoning |
| Draft Customer Message | LLM (MAF Agent) | Generate the customer-facing response |

### Rule-Based Components

| Component | Purpose |
|-----------|---------|
| Normalize Request | Input validation, empty/language checks |
| Policy Gate | Route by classification + escalation rules |
| Operational Action Artifact | Build refund/cancellation action context |
| Escalation Artifact | Build escalation action context |
| Assemble Result | Combine into SupportRequestResult |

## Project Structure

### Documentation (this feature)

```text
specs/001-support-request-processor/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── tasks.md
```

### Source Code

```text
support-agent-python/
├── main.py                          # Console entry point (existing, no changes)
├── .env                             # Azure OpenAI credentials
├── requirements.txt                 # Dependencies (existing)
├── data/
│   ├── support_handbook.md          # Policy document (existing)
│   └── sample_requests.md           # Test scenarios (existing)
└── app/
    ├── __init__.py                  # (existing)
    ├── models.py                    # Data models (existing, extended with ClassificationResult, PolicyRoute, ActionContext)
    ├── console_ui.py                # Console formatting (existing, no changes)
    ├── renderer.py                  # Result display (existing, no changes)
    ├── processor.py                 # SupportRequestProcessor — orchestrates the pipeline
    ├── agents/
    │   ├── __init__.py
    │   ├── client.py                # Shared LLM client factory
    │   ├── classifier.py            # Intake Classifier Agent
    │   └── responder.py             # Draft Customer Message Agent
    └── workflow/
        ├── __init__.py
        ├── normalize.py             # Normalize Request (rule-based: validate, mask PII, detect language)
        ├── policy_gate.py           # Policy Gate routing (rule-based)
        ├── action_artifacts.py      # Refund/Cancellation/Escalation artifacts (rule-based)
        ├── ticket_mock.py           # Mock ticket creation (logs to console; replaced by real system in Lab 2)
        └── assembler.py             # Assemble Result (rule-based)
```

**Structure Decision**: Extend the existing `support-agent-python/app/` directory with two new subpackages: `agents/` for LLM agents and `workflow/` for rule-based pipeline components. The existing files (`main.py`, `models.py`, `renderer.py`, `console_ui.py`) remain unchanged. The old `agent.py` placeholder is replaced by the new `agents/` package.

## Complexity Tracking

No constitution violations to justify.