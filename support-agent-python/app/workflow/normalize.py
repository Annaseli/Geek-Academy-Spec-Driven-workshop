import re

from app.models import (
    ActionTaken,
    Intent,
    Sentiment,
    SupportRequestResult,
    Urgency,
)


_PII_EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
_PII_PHONE_RE = re.compile(r"\+?\d[\d\s\-().]{7,}\d")
_PII_FROM_RE = re.compile(r"(?i)^From:\s*(.+)$", re.MULTILINE)
_PII_SIGNOFF_RE = re.compile(
    r"(?i)(?:thanks|thank you|regards|best|cheers|sincerely|yours),?\s*\n+\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*$"
)

_FROM_EMAIL_RE = re.compile(r"(?i)^From:\s*\S*?([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)", re.MULTILINE)

_NON_ASCII_THRESHOLD = 0.3


def extract_email(message: str) -> str | None:
    """Extract customer email from the From: header before PII masking."""
    match = _FROM_EMAIL_RE.search(message)
    if match:
        return match.group(1)
    return None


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

    # Extract names to mask from From: headers and sign-offs
    names_to_mask: list[str] = []
    for match in _PII_FROM_RE.finditer(text):
        name = match.group(1).strip()
        # From line might be "Name <email>" or just a name
        name = re.sub(r"<[^>]+>", "", name).strip()
        if name and not name.startswith("["):
            names_to_mask.append(name)

    for match in _PII_SIGNOFF_RE.finditer(text):
        names_to_mask.append(match.group(1).strip())

    for name in names_to_mask:
        text = text.replace(name, "[NAME]")

    return text