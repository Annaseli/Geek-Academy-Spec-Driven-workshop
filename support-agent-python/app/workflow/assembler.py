from app.models import (
    ActionContext,
    ActionTaken,
    ClassificationResult,
    SupportRequestResult,
)


_NEXT_ACTION_MAP = {
    ActionTaken.ReplySent: None,
    ActionTaken.ClarificationRequested: "Wait for customer to provide the requested details.",
    ActionTaken.EscalatedToHuman: "Senior support team will review within ~4 business hours.",
    ActionTaken.RefundTicketCreated: "Monitor refund processing — 5-7 business days to original payment method.",
    ActionTaken.CancellationTicketCreated: "Cancellation effective immediately; access continues until end of billing period.",
    ActionTaken.None_: None,
}


def assemble(
    classification: ClassificationResult,
    action_context: ActionContext,
    customer_facing_response: str,
) -> SupportRequestResult:
    reasoning = list(classification.reasoning)

    if action_context.policy_notes:
        reasoning.append(f"Policy applied: {'; '.join(action_context.policy_notes)}")

    if action_context.escalation_reason:
        reasoning.append(f"Escalation reason: {action_context.escalation_reason}")

    if action_context.mock_ticket_id:
        reasoning.append(f"Ticket created: {action_context.mock_ticket_id}")

    recommended = _NEXT_ACTION_MAP.get(action_context.action_taken)

    return SupportRequestResult(
        intent=classification.intent,
        sentiment=classification.sentiment,
        urgency=classification.urgency,
        reasoning=reasoning,
        action_taken=action_context.action_taken,
        customer_facing_response=customer_facing_response,
        recommended_next_action=recommended,
    )