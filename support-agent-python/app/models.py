from dataclasses import dataclass
from enum import Enum


class Intent(Enum):
    Unclear = "Unclear"
    Refund = "Refund"
    Cancellation = "Cancellation"
    Question = "Question"
    Complaint = "Complaint"


class Sentiment(Enum):
    Neutral = "Neutral"
    Frustrated = "Frustrated"
    Angry = "Angry"
    Confused = "Confused"


class Urgency(Enum):
    Low = "Low"
    Medium = "Medium"
    High = "High"


class ActionTaken(Enum):
    None_ = "None"
    ReplySent = "ReplySent"
    ClarificationRequested = "ClarificationRequested"
    EscalatedToHuman = "EscalatedToHuman"
    RefundTicketCreated = "RefundTicketCreated"
    CancellationTicketCreated = "CancellationTicketCreated"


class PolicyRoute(Enum):
    ReplyOrClarify = "ReplyOrClarify"
    RefundAction = "RefundAction"
    CancellationAction = "CancellationAction"
    Escalation = "Escalation"


@dataclass(frozen=True)
class CustomerRecord:
    email: str
    name: str
    plan: str
    signup_date: str
    last_charge_amount: float
    last_charge_date: str
    refunds_last_12_months: int
    contacts_last_30_days: int
    account_status: str


@dataclass(frozen=True)
class ClassificationResult:
    intent: Intent
    sentiment: Sentiment
    urgency: Urgency
    reasoning: list[str]
    needs_clarification: bool
    is_multi_intent: bool
    detected_language: str


@dataclass(frozen=True)
class ActionContext:
    route: PolicyRoute
    action_taken: ActionTaken
    escalation_reason: str | None
    policy_notes: list[str]
    mock_ticket_id: str | None


@dataclass(frozen=True)
class SupportRequestResult:
    intent: Intent
    sentiment: Sentiment
    urgency: Urgency
    reasoning: list[str]
    action_taken: ActionTaken
    customer_facing_response: str
    recommended_next_action: str | None
