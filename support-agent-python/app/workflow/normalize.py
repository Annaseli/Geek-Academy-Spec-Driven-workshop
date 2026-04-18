import re

from app.models import (
    ActionTaken,
    ActionContext,
    Intent,
    PolicyRoute,
    Sentiment,
    SupportRequestResult,
    Urgency,
)


_PII_EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
_PII_PHONE_RE = re.compile(r"\+?\d[\d\s\-().]{7,}\d")

_NON_ASCII_THRESHOLD = 0.3


def normalize(message: str) -> str | SupportRequestResult:
    """Normalize the customer message.

    Returns the cleaned message string on success, or a SupportRequestResult
    directly if the message should be short-circuited (empty, non-English).
    """
    stripped = message.strip()

    if not stripped:
        return SupportRequestResult(
            intent=Intent.Unclear,
            sentiment=Sentiment.Neutral,
            urgency=Urgency.Low,
            reasoning=["Message was empty or whitespace-only."],
            action_taken=ActionTaken.None_,
            customer_facing_response=(
                "It looks like your message was empty. "
                "Could you please describe your support request so we can help?"
            ),
            recommended_next_action=None,
        )

    if _looks_non_english(stripped):
        return SupportRequestResult(
            intent=Intent.Unclear,
            sentiment=Sentiment.Neutral,
            urgency=Urgency.Low,
            reasoning=["Message appears to be written in a non-English language."],
            action_taken=ActionTaken.None_,
            customer_facing_response=(
                "It looks like your message may not be in English. "
                "We currently only support English — could you please "
                "rewrite your request in English so we can assist you?"
            ),
            recommended_next_action=None,
        )

    masked = _mask_pii(stripped)
    return masked


def _looks_non_english(text: str) -> bool:
    if not text:
        return False
    non_ascii = sum(1 for ch in text if ord(ch) > 127)
    ratio = non_ascii / len(text)
    return ratio > _NON_ASCII_THRESHOLD


def _mask_pii(text: str) -> str:
    text = _PII_EMAIL_RE.sub("[EMAIL]", text)
    text = _PII_PHONE_RE.sub("[PHONE]", text)
    return text