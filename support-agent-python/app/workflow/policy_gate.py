import re

from app.models import ClassificationResult, CustomerRecord, Intent, PolicyRoute, Sentiment, Urgency


_LEGAL_KEYWORDS = re.compile(
    r"\b(lawyer|attorney|legal|chargeback|dispute|gdpr|regulator|lawsuit|sue)\b",
    re.IGNORECASE,
)
_MANAGER_KEYWORDS = re.compile(
    r"\b(manager|supervisor|escalate|someone in charge|speak to a manager)\b",
    re.IGNORECASE,
)
_PRIOR_CONVERSATION_KEYWORDS = re.compile(
    r"\b(as i said|last time|already told|previous (email|ticket|conversation)|again about)\b",
    re.IGNORECASE,
)
_AMOUNT_RE = re.compile(r"\$\s*(\d[\d,]*\.?\d*)")


def route(classification: ClassificationResult, original_message: str, customer: CustomerRecord | None = None) -> PolicyRoute:
    # Check escalation criteria (FR-008)

    # Explicit manager/supervisor request
    if _MANAGER_KEYWORDS.search(original_message):
        return PolicyRoute.Escalation

    # Legal/chargeback language
    if _LEGAL_KEYWORDS.search(original_message):
        return PolicyRoute.Escalation

    # Billing dispute over $100
    amounts = _AMOUNT_RE.findall(original_message)
    for amount_str in amounts:
        amount = float(amount_str.replace(",", ""))
        if amount > 100:
            return PolicyRoute.Escalation

    # Abusive tone: Angry sentiment + High urgency
    if classification.sentiment == Sentiment.Angry and classification.urgency == Urgency.High:
        return PolicyRoute.Escalation

    # References to prior conversations
    if _PRIOR_CONVERSATION_KEYWORDS.search(original_message):
        return PolicyRoute.Escalation

    # Customer data: 3+ contacts in last 30 days → escalation
    if customer and customer.contacts_last_30_days >= 3:
        return PolicyRoute.Escalation

    # If classifier flagged needs_clarification, always route to clarify first
    # even if the intent seems clear — we need details before acting
    if classification.needs_clarification:
        return PolicyRoute.ReplyOrClarify

    # Route by intent
    if classification.intent == Intent.Refund:
        return PolicyRoute.RefundAction

    if classification.intent == Intent.Cancellation:
        return PolicyRoute.CancellationAction

    # Question, Complaint, Unclear → reply or clarify
    return PolicyRoute.ReplyOrClarify