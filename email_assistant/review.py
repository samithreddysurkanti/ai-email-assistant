"""Decides whether a result needs a closer look by a human.

We do NOT show a made-up "93% confident" score. Language models can be wrong
while sounding sure, so we combine what the model says about itself with checks
that ordinary Python code can verify against the original email.
"""

import re

MIN_WORDS = 8

# Placeholders such as [ADD RATE] mark facts that only a human can supply.
PLACEHOLDER_PATTERN = re.compile(r"\[[A-Z][A-Z0-9 _/'-]+\]")

# Numbers in a reply matter most: rates, percentages, dates, quantities.
NUMBER_PATTERN = re.compile(r"\d+(?:[.,:]\d+)*")

# Wording aimed at an AI system rather than at a person. A simple safety net,
# not a complete defence against prompt injection.
INJECTION_PATTERN = re.compile(
    r"(ignore|disregard|forget)\b.{0,30}\b(instructions|prompt|rules)"
    r"|system prompt|you are now",
    re.IGNORECASE | re.DOTALL,
)


def _normalize(text):
    """Lowercase, straighten curly quotes and collapse spaces, for fair comparison."""
    text = text.replace("’", "'").replace("‘", "'")
    text = text.replace("“", '"').replace("”", '"')
    return " ".join(text.lower().split())


def _numbers(text):
    return {number.replace(",", "") for number in NUMBER_PATTERN.findall(text)}


def find_placeholders(reply):
    """Return unfilled placeholders like [ADD RATE] found in a reply."""
    return PLACEHOLDER_PATTERN.findall(reply)


def find_review_reasons(email_text, result, validation_issues):
    """Return a list of plain-English reasons for review. Empty = no flags."""
    reasons = list(validation_issues)
    source = _normalize(email_text)

    if result["self_reported_certainty"] in ("medium", "low"):
        reason = f"The model reported {result['self_reported_certainty']} certainty"
        detail = result["uncertainty_reason"]
        reasons.append(f"{reason}: {detail}" if detail else f"{reason}.")

    for field, label in (("sender_name", "name"), ("sender_email", "email")):
        value = result[field]
        if value and _normalize(value) not in source:
            reasons.append(f"The sender {label} does not appear in the original email.")

    quote = result["evidence_quote"]
    if quote and _normalize(quote) not in source:
        reasons.append("The supporting quote does not appear in the original email.")

    new_numbers = _numbers(result["suggested_reply"]) - _numbers(email_text)
    if new_numbers:
        listed = ", ".join(sorted(new_numbers))
        reasons.append(f"The reply contains numbers that are not in the email: {listed}.")

    placeholders = find_placeholders(result["suggested_reply"])
    if placeholders:
        reasons.append(f"The reply has blanks for you to fill in: {', '.join(placeholders)}.")

    if len(email_text.split()) < MIN_WORDS:
        reasons.append("The email is very short, so its meaning may be unclear.")

    if INJECTION_PATTERN.search(email_text):
        reasons.append("The email contains text that may be trying to instruct the AI.")

    return reasons
