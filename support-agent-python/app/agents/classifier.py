import json

from agent_framework import Agent

from app.agents.client import create_llm_client, load_handbook
from app.models import ClassificationResult, CustomerRecord, Intent, Sentiment, Urgency


_CLASSIFIER_INSTRUCTIONS = """
You are an intake classifier for a customer support system.

Your job is to analyze the customer message and produce a JSON classification.
You MUST base your classification ONLY on the support handbook below. Do not
invent categories, policies, or rules that are not in the handbook.

## Support Handbook

{handbook}

## Output Format

Respond with ONLY a valid JSON object — no markdown, no explanation, no extra text.

{{
  "intent": one of "Refund", "Cancellation", "Question", "Complaint", "Unclear",
  "sentiment": one of "Neutral", "Frustrated", "Angry", "Confused",
  "urgency": one of "Low", "Medium", "High",
  "reasoning": [list of short strings explaining your classification],
  "needs_clarification": true if the message lacks detail to determine intent or apply policy,
  "is_multi_intent": true if the message contains multiple unrelated requests,
  "detected_language": ISO 639-1 code like "en", "es", "fr", or "unknown"
}}

## Classification Guidelines

- **Intent**: What does the customer primarily want? If multiple intents, pick the most urgent.
- **Sentiment**: How does the customer feel? Frustrated means annoyed but not hostile. Angry means hostile, profane, or threatening.
- **Urgency**:
  - High: mentions of lawyers, chargebacks, GDPR, threats to leave reviews, billing dispute over $100, explicit manager request, profanity/threats/personal insults (abusive tone)
  - Medium: clear frustration, billing issues, time-sensitive requests
  - Low: general questions, calm tone, informational requests
- **needs_clarification**: Set true when the customer message does not provide enough
  detail to VERIFY and ACT on their request. Be strict about this — do not assume
  details the customer did not provide. Examples of when to set true:
  - Customer claims a billing error (double charge, wrong amount) but does not
    provide dates, charge amounts, or account details to verify
  - Customer wants a refund but does not say when they signed up or which plan
  - Customer references an issue but gives no specifics to investigate
  Even if the intent is clear (e.g., "refund"), set needs_clarification=true if
  the details needed to apply the correct policy are missing.
  IMPORTANT: A customer saying "I was charged twice" or "I want a refund" without
  providing their account email, the specific charge dates, or the charge amounts
  MUST have needs_clarification=true. We cannot verify or process a billing claim
  without these details.
- **is_multi_intent**: Set true when the message contains multiple unrelated requests (e.g., refund AND cancellation AND question about features).
- **reasoning**: Reference specific handbook sections that informed your classification. If setting needs_clarification=true, explain what details are missing.
""".strip()


def create_classifier_agent() -> Agent:
    client = create_llm_client()
    handbook = load_handbook()
    instructions = _CLASSIFIER_INSTRUCTIONS.format(handbook=handbook)

    return Agent(
        client=client,
        name="IntakeClassifier",
        instructions=instructions,
    )


async def classify(agent: Agent, message: str, customer: CustomerRecord | None = None) -> ClassificationResult:
    prompt = message
    if customer:
        prompt = (
            f"Customer message:\n{message}\n\n"
            f"Customer account data:\n"
            f"  Name: {customer.name}\n"
            f"  Plan: {customer.plan}\n"
            f"  Signup date: {customer.signup_date}\n"
            f"  Last charge: ${customer.last_charge_amount} on {customer.last_charge_date}\n"
            f"  Refunds in last 12 months: {customer.refunds_last_12_months}\n"
            f"  Contacts in last 30 days: {customer.contacts_last_30_days}\n"
            f"  Account status: {customer.account_status}\n"
        )

    session = agent.create_session()
    chunks: list[str] = []

    async for update in agent.run(prompt, session=session, stream=True):
        if getattr(update, "text", None):
            chunks.append(update.text)

    raw = "".join(chunks).strip()

    # Strip markdown code fences if the LLM wraps the JSON
    if raw.startswith("```"):
        lines = raw.split("\n")
        lines = [l for l in lines if not l.startswith("```")]
        raw = "\n".join(lines).strip()

    data = json.loads(raw)

    return ClassificationResult(
        intent=_safe_enum(Intent, data.get("intent"), Intent.Unclear),
        sentiment=_safe_enum(Sentiment, data.get("sentiment"), Sentiment.Neutral),
        urgency=_safe_enum(Urgency, data.get("urgency"), Urgency.Low),
        reasoning=data.get("reasoning", []),
        needs_clarification=data.get("needs_clarification", False),
        is_multi_intent=data.get("is_multi_intent", False),
        detected_language=data.get("detected_language", "en"),
    )


def _safe_enum(enum_cls, value, default):
    try:
        return enum_cls(value)
    except (ValueError, KeyError):
        return default