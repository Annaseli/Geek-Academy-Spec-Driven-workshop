from app.models import ActionContext, ActionTaken, ClassificationResult, PolicyRoute
from app.workflow.ticket_mock import create_mock_ticket


def build_reply_context(classification: ClassificationResult) -> ActionContext:
    policy_notes = []
    if classification.intent.value == "Question":
        policy_notes.append("Answer based on handbook; do not invent features or policies.")
    elif classification.intent.value == "Complaint":
        policy_notes.append("Acknowledge concern; follow tone guidelines from handbook.")
    else:
        policy_notes.append("Respond based on available handbook information.")

    return ActionContext(
        route=PolicyRoute.ReplyOrClarify,
        action_taken=ActionTaken.ReplySent,
        escalation_reason=None,
        policy_notes=policy_notes,
        mock_ticket_id=None,
    )


def build_clarification_context(classification: ClassificationResult) -> ActionContext:
    policy_notes = ["Customer message lacks sufficient detail to determine intent or apply policy."]
    return ActionContext(
        route=PolicyRoute.ReplyOrClarify,
        action_taken=ActionTaken.ClarificationRequested,
        escalation_reason=None,
        policy_notes=policy_notes,
        mock_ticket_id=None,
    )


def build_refund_context(classification: ClassificationResult) -> ActionContext:
    policy_notes = [
        "Refunds within first 30 days: approve without requiring justification.",
        "After first month: approve for service outages, billing errors, or first-time polite customers.",
        "Do not refund retroactively for forgetting to cancel (most recent month goodwill at most).",
        "One goodwill refund per customer per year.",
        "Refund goes to original payment method, 5-7 business days.",
    ]
    ticket_id = create_mock_ticket("REFUND", f"Intent: {classification.intent.value}")
    return ActionContext(
        route=PolicyRoute.RefundAction,
        action_taken=ActionTaken.RefundTicketCreated,
        escalation_reason=None,
        policy_notes=policy_notes,
        mock_ticket_id=ticket_id,
    )


def build_cancellation_context(classification: ClassificationResult) -> ActionContext:
    policy_notes = [
        "If customer wants to cancel, process it — do not try to retain.",
        "Cancellation is effective immediately; access until end of billing period.",
        "Data retained for 90 days after cancellation.",
        "Self-serve export tool in settings; if broken, file engineering ticket and keep account active.",
        "No pause feature exists — cancel and resubscribe later.",
    ]
    ticket_id = create_mock_ticket("CANCELLATION", f"Intent: {classification.intent.value}")
    return ActionContext(
        route=PolicyRoute.CancellationAction,
        action_taken=ActionTaken.CancellationTicketCreated,
        escalation_reason=None,
        policy_notes=policy_notes,
        mock_ticket_id=ticket_id,
    )


def build_escalation_context(
    classification: ClassificationResult,
    reason: str,
) -> ActionContext:
    policy_notes = [
        "Escalations go to senior support via internal ticket tagged ESCALATE.",
        "SLA: ~4 business hours during weekdays; best-effort on weekends.",
        "Do not promise a specific resolution time.",
    ]
    ticket_id = create_mock_ticket("ESCALATION", reason)
    return ActionContext(
        route=PolicyRoute.Escalation,
        action_taken=ActionTaken.EscalatedToHuman,
        escalation_reason=reason,
        policy_notes=policy_notes,
        mock_ticket_id=ticket_id,
    )


def build_action_context(
    route: PolicyRoute,
    classification: ClassificationResult,
    escalation_reason: str | None = None,
) -> ActionContext:
    if route == PolicyRoute.Escalation:
        return build_escalation_context(classification, escalation_reason or "Matched escalation criteria")
    if route == PolicyRoute.RefundAction:
        return build_refund_context(classification)
    if route == PolicyRoute.CancellationAction:
        return build_cancellation_context(classification)
    # ReplyOrClarify
    if classification.needs_clarification:
        return build_clarification_context(classification)
    return build_reply_context(classification)