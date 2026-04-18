from app.agents.classifier import classify, create_classifier_agent
from app.agents.responder import create_responder_agent, draft_response
from app.models import SupportRequestResult
from app.workflow.action_artifacts import build_action_context
from app.workflow.assembler import assemble
from app.workflow.normalize import normalize
from app.workflow.policy_gate import route


class SupportRequestProcessor:
    def __init__(self) -> None:
        self._classifier = create_classifier_agent()
        self._responder = create_responder_agent()

    async def process(self, customer_message: str) -> SupportRequestResult:
        # Step 1: Normalize
        normalized = normalize(customer_message)
        if isinstance(normalized, SupportRequestResult):
            return normalized  # short-circuit for empty/non-English

        # Step 2: Classify
        classification = await classify(self._classifier, normalized)

        # Step 3: Policy gate
        policy_route = route(classification, customer_message)

        # Step 4: Build action context
        escalation_reason = _infer_escalation_reason(policy_route, classification, customer_message)
        action_context = build_action_context(policy_route, classification, escalation_reason)

        # Step 5: Draft customer message
        classification_summary = (
            f"Intent: {classification.intent.value}, "
            f"Sentiment: {classification.sentiment.value}, "
            f"Urgency: {classification.urgency.value}"
        )
        response_text = await draft_response(
            self._responder, customer_message, classification_summary, action_context
        )

        # Step 6: Assemble result
        return assemble(classification, action_context, response_text)


def _infer_escalation_reason(policy_route, classification, message: str) -> str | None:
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
    return "Matched escalation criteria."