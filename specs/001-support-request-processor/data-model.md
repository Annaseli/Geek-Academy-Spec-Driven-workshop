# Data Model: Customer Support Request Processor

**Branch**: `001-support-request-processor` | **Date**: 2026-04-17

## Existing Entities (from skeleton — no changes)

### Intent (Enum)
Represents what the customer wants.
- `Unclear` — intent cannot be determined
- `Refund` — customer is requesting money back
- `Cancellation` — customer wants to cancel their plan
- `Question` — customer is asking for information
- `Complaint` — customer is expressing dissatisfaction

### Sentiment (Enum)
Represents the customer's emotional state.
- `Neutral` — calm, matter-of-fact
- `Frustrated` — annoyed but not hostile
- `Angry` — hostile, aggressive, or abusive
- `Confused` — uncertain, lost

### Urgency (Enum)
Represents how urgently the request needs handling.
- `Low` — standard handling
- `Medium` — should be prioritized
- `High` — immediate attention required (escalation triggers)

### ActionTaken (Enum)
Represents what the system decided to do.
- `None_` — no action taken
- `ReplySent` — standard response sent
- `ClarificationRequested` — asked customer for more information
- `EscalatedToHuman` — forwarded to senior support team
- `RefundTicketCreated` — refund ticket created
- `CancellationTicketCreated` — cancellation ticket created

### SupportRequestResult (dataclass)
The complete output of processing one customer message.
- `intent`: Intent
- `sentiment`: Sentiment
- `urgency`: Urgency
- `reasoning`: list[str] — step-by-step explanation of classification and policy application
- `action_taken`: ActionTaken
- `customer_facing_response`: str — the text the customer sees
- `recommended_next_action`: str | None — suggestion for follow-up

## New Internal Entities (pipeline intermediaries)

### ClassificationResult (dataclass — new)
Output of the Intake Classifier Agent. Parsed from LLM JSON response.
- `intent`: Intent
- `sentiment`: Sentiment
- `urgency`: Urgency
- `reasoning`: list[str]
- `needs_clarification`: bool — whether the classifier determined insufficient detail
- `is_multi_intent`: bool — whether multiple intents were detected
- `detected_language`: str — language of the message (e.g., "en", "es", "unknown")

### PolicyRoute (Enum — new)
The routing decision made by the Policy Gate.
- `ReplyOrClarify` — standard reply or clarification path
- `RefundAction` — refund operational action path
- `CancellationAction` — cancellation operational action path
- `Escalation` — escalation path

### ActionContext (dataclass — new)
Context built by the action artifact steps, passed to the Draft Customer Message agent.
- `route`: PolicyRoute
- `action_taken`: ActionTaken
- `escalation_reason`: str | None — why the case was escalated (if applicable)
- `policy_notes`: list[str] — relevant handbook rules for this case
- `mock_ticket_id`: str | None — ID of the mock ticket created (if applicable)

## Entity Relationships

```
Customer Message (str)
       │
       ↓ normalize
Normalized Message (str)
       │
       ↓ classify
ClassificationResult
       │
       ↓ policy gate
PolicyRoute
       │
       ↓ action artifact
ActionContext
       │
       ↓ draft + assemble
SupportRequestResult
```