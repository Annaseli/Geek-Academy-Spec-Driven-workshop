from datetime import date, datetime

from app.models import ActionContext, ActionTaken, ClassificationResult, CustomerRecord, PolicyRoute
from app.workflow import mcp_client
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


async def build_refund_context(
    classification: ClassificationResult,
    customer_email: str | None,
    customer: CustomerRecord | None,
) -> ActionContext:
    policy_notes = [
        "Refunds within first 30 days: approve without requiring justification.",
        "After first month: approve for service outages, billing errors, or first-time polite customers.",
        "Do not refund retroactively for forgetting to cancel (most recent month goodwill at most).",
        "One goodwill refund per customer per year.",
        "Refund goes to original payment method, 5-7 business days.",
    ]

    # Check refund eligibility if customer data is available
    if customer:
        signup = datetime.strptime(customer.signup_date, "%Y-%m-%d").date()
        days_since_signup = (date.today() - signup).days
        if days_since_signup <= 30:
            policy_notes.append(f"Customer signed up {days_since_signup} days ago — within 30-day refund window.")
        else:
            policy_notes.append(f"Customer signed up {days_since_signup} days ago — outside 30-day window.")

        if customer.refunds_last_12_months >= 1:
            policy_notes.append(f"Customer has had {customer.refunds_last_12_months} refund(s) in last 12 months — one goodwill refund per year limit may apply.")

    details = f"Refund request. Intent: {classification.intent.value}"
    if customer:
        details += f", Plan: {customer.plan}, Charge: ${customer.last_charge_amount}"

    ticket_id = await _create_ticket_with_fallback("refund", customer_email or "unknown", details)

    return ActionContext(
        route=PolicyRoute.RefundAction,
        action_taken=ActionTaken.RefundTicketCreated,
        escalation_reason=None,
        policy_notes=policy_notes,
        mock_ticket_id=ticket_id,
    )


async def build_cancellation_context(
    classification: ClassificationResult,
    customer_email: str | None,
    customer: CustomerRecord | None,
) -> ActionContext:
    policy_notes = [
        "If customer wants to cancel, process it — do not try to retain.",
        "Cancellation is effective immediately; access until end of billing period.",
        "Data retained for 90 days after cancellation.",
        "Self-serve export tool in settings; if broken, file engineering ticket and keep account active.",
        "No pause feature exists — cancel and resubscribe later.",
    ]

    details = f"Cancellation request. Intent: {classification.intent.value}"
    if customer:
        details += f", Plan: {customer.plan}"

    ticket_id = await _create_ticket_with_fallback("cancellation", customer_email or "unknown", details)

    return ActionContext(
        route=PolicyRoute.CancellationAction,
        action_taken=ActionTaken.CancellationTicketCreated,
        escalation_reason=None,
        policy_notes=policy_notes,
        mock_ticket_id=ticket_id,
    )


async def build_escalation_context(
    classification: ClassificationResult,
    customer_email: str | None,
    customer: CustomerRecord | None,
    reason: str,
) -> ActionContext:
    policy_notes = [
        "Escalations go to senior support via internal ticket tagged ESCALATE.",
        "SLA: ~4 business hours during weekdays; best-effort on weekends.",
        "Do not promise a specific resolution time.",
    ]

    details = f"Escalation: {reason}"
    if customer:
        details += f", Plan: {customer.plan}, Contacts last 30 days: {customer.contacts_last_30_days}"

    ticket_id = await _create_ticket_with_fallback("escalation", customer_email or "unknown", details)

    return ActionContext(
        route=PolicyRoute.Escalation,
        action_taken=ActionTaken.EscalatedToHuman,
        escalation_reason=reason,
        policy_notes=policy_notes,
        mock_ticket_id=ticket_id,
    )


async def build_action_context(
    route: PolicyRoute,
    classification: ClassificationResult,
    customer_email: str | None = None,
    customer: CustomerRecord | None = None,
    escalation_reason: str | None = None,
) -> ActionContext:
    if route == PolicyRoute.Escalation:
        return await build_escalation_context(classification, customer_email, customer, escalation_reason or "Matched escalation criteria")
    if route == PolicyRoute.RefundAction:
        return await build_refund_context(classification, customer_email, customer)
    if route == PolicyRoute.CancellationAction:
        return await build_cancellation_context(classification, customer_email, customer)
    # ReplyOrClarify
    if classification.needs_clarification:
        return build_clarification_context(classification)
    return build_reply_context(classification)


async def _create_ticket_with_fallback(ticket_type: str, customer_email: str, details: str) -> str:
    """Try MCP create_ticket first, fall back to mock on failure."""
    ticket_id = await mcp_client.create_ticket(ticket_type, customer_email, details)
    if ticket_id:
        return ticket_id
    return create_mock_ticket(ticket_type.upper(), details)