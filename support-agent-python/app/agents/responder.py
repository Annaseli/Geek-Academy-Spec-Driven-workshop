from agent_framework import Agent

from app.agents.client import create_llm_client, load_handbook
from app.models import ActionContext, CustomerRecord


_RESPONDER_INSTRUCTIONS = """
You are a customer support responder. Your job is to write the customer-facing
response based on the classification and action context provided.

## Rules

- Follow the tone guidelines: short, human, acknowledge the customer's concern
  before jumping to the answer.
- NEVER fabricate policies, features, or promises. Only reference what is in the
  support handbook below.
- NEVER use generic templates. Each response must feel specific to the customer's
  situation.
- If the action is a clarification request, ask for the specific missing details
  the customer needs to provide.
- If the action is escalation, confirm the escalation, mention a senior team
  member will review, and give a general timeframe (~4 business hours during
  weekdays) without promising a specific time.
- If the message contains multiple requests, address the primary/most urgent
  intent and briefly acknowledge the others.
- If the customer is venting with no clear ask, acknowledge their frustration
  empathetically and offer to help if they can describe what they need.
- Always sign off with "Best, Anna" at the end of the response.

## Support Handbook

{handbook}

## Context for this message

Classification: {{classification}}
Action taken: {{action_taken}}
Policy notes: {{policy_notes}}
Escalation reason: {{escalation_reason}}

Write ONLY the customer-facing response text. No JSON, no metadata, no
explanation — just the message the customer will read.
""".strip()


def create_responder_agent() -> Agent:
    client = create_llm_client()
    handbook = load_handbook()
    instructions = _RESPONDER_INSTRUCTIONS.format(handbook=handbook)

    return Agent(
        client=client,
        name="DraftCustomerMessage",
        instructions=instructions,
    )


async def draft_response(
    agent: Agent,
    customer_message: str,
    classification_summary: str,
    action_context: ActionContext,
    customer: CustomerRecord | None = None,
) -> str:
    prompt = (
        f"Customer message:\n{customer_message}\n\n"
        f"Classification: {classification_summary}\n"
        f"Action taken: {action_context.action_taken.value}\n"
        f"Policy notes: {'; '.join(action_context.policy_notes)}\n"
        f"Escalation reason: {action_context.escalation_reason or 'N/A'}\n"
    )
    if customer:
        prompt += (
            f"\nCustomer account data:\n"
            f"  Name: {customer.name}\n"
            f"  Plan: {customer.plan}\n"
            f"  Signup date: {customer.signup_date}\n"
            f"  Last charge: ${customer.last_charge_amount} on {customer.last_charge_date}\n"
            f"  Refunds in last 12 months: {customer.refunds_last_12_months}\n"
            f"  Account status: {customer.account_status}\n"
            f"\nUse the customer's name when addressing them.\n"
        )

    session = agent.create_session()
    chunks: list[str] = []

    async for update in agent.run(prompt, session=session, stream=True):
        if getattr(update, "text", None):
            chunks.append(update.text)

    return "".join(chunks).strip()