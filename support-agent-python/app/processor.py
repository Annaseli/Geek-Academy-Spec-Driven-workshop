from app.agents.classifier import classify, create_classifier_agent
from app.agents.responder import create_responder_agent, draft_response
from app.models import CustomerRecord, SupportRequestResult
from app.workflow.action_artifacts import build_action_context
from app.workflow.assembler import assemble
from app.workflow.mcp_client import lookup_customer
from app.workflow.normalize import extract_email, normalize
from app.workflow.policy_gate import route


class SupportRequestProcessor:
    def __init__(self) -> None:
        self._classifier = create_classifier_agent()
        self._responder = create_responder_agent()

    async def process(self, customer_message: str) -> SupportRequestResult:
        # Step 0: Extract email before masking
        customer_email = extract_email(customer_message)

        # Step 1: Normalize (mask PII, check empty/non-English)
        normalized = normalize(customer_message)
        if isinstance(normalized, SupportRequestResult):
            return normalized  # short-circuit for empty/non-English

        # Step 1.5: MCP customer lookup
        customer: CustomerRecord | None = None
        if customer_email:
            customer = await lookup_customer(customer_email)

        # Step 2: Classify (with customer data if available)
        classification = await classify(self._classifier, normalized, customer)

        # Step 3: Policy gate (with customer data if available)
        policy_route = route(classification, customer_message, customer)

        # Step 4: Build action context (with customer data for eligibility checks + MCP ticket creation)
        escalation_reason = _infer_escalation_reason(policy_route, classification, customer_message, customer)
        action_context = await build_action_context(policy_route, classification, customer_email, customer, escalation_reason)

        # Step 5: Draft customer message (with customer data for personalization)
        classification_summary = (
            f"Intent: {classification.intent.value}, "
            f"Sentiment: {classification.sentiment.value}, "
            f"Urgency: {classification.urgency.value}"
        )
        response_text = await draft_response(
            self._responder, customer_message, classification_summary, action_context, customer
        )

        # Step 6: Assemble result
        return assemble(classification, action_context, response_text)


def _infer_escalation_reason(policy_route, classification, message: str, customer: CustomerRecord | None) -> str | None:
    if policy_route.value != "Escalation":
        return None

    import re
    msg_lower = message.lower()
    if re.search(r"\b(manager|supervisor|escalate)\b", msg_lower):
        return "Customer explicitly requested manager/supervisor."
    if re.search(r"\b(lawyer|attorney|legal|chargeback|gdpr|regulator)\b", msg_lower):
        return "Message contains legal/chargeback language."
    if re.search(r"\$\s*(\d[\d,]*\.?\d*)", message):
        return "Billing dispute over $100."
    if classification.sentiment.value == "Angry" and classification.urgency.value == "High":
        return "Abusive tone detected (angry sentiment + high urgency)."
    if re.search(r"\b(as i said|last time|already told|previous)\b", msg_lower):
        return "Customer references prior conversations; no ticket history available."
    if customer and customer.contacts_last_30_days >= 3:
        return f"Customer has contacted support {customer.contacts_last_30_days} times in the last 30 days."
    return "Matched escalation criteria."