"""Checks the AI's answer before the rest of the app is allowed to use it.

There are two kinds of problem:
* Unusable answer (not JSON, or not a JSON object) -> raise InvalidAIResponse.
* Usable answer with a bad field -> use a safe empty value and record an issue.
  Any recorded issue later sends the email to human review.
"""

import json
import re

from .schema import CATEGORIES, CERTAINTY_LEVELS

EMAIL_PATTERN = re.compile(r"[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+")


class InvalidAIResponse(Exception):
    """The AI's answer could not be read as a JSON object."""


def parse_json(raw_text):
    """Turn the AI's text into a Python dictionary, or raise InvalidAIResponse."""
    try:
        data = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError) as error:
        raise InvalidAIResponse("The AI response was not valid JSON.") from error
    if not isinstance(data, dict):
        raise InvalidAIResponse("The AI response was JSON, but not an object.")
    return data


def validate_response(raw_text):
    """Return (clean_data, issues). Every expected field exists in clean_data."""
    data = parse_json(raw_text)
    issues = []

    def required_text(field):
        value = data.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip()
        issues.append(f"The AI response had a missing or invalid field: {field}.")
        return ""

    def optional_text(field):
        # null is a legitimate answer here: many emails contain no sender name.
        value = data.get(field)
        if field in data and value is None:
            return None
        if isinstance(value, str):
            return value.strip() or None
        issues.append(f"The AI response had a missing or invalid field: {field}.")
        return None

    def choice(field, allowed):
        value = data.get(field)
        if isinstance(value, str) and value in allowed:
            return value
        issues.append(f"The AI response had a missing or unknown value for: {field}.")
        return None  # We never guess a category on the model's behalf.

    details = data.get("important_details")
    if not isinstance(details, list):
        issues.append("The AI response had a missing or invalid field: important_details.")
        details = []
    clean_details = [d.strip() for d in details if isinstance(d, str) and d.strip()]
    if len(clean_details) != len(details):
        issues.append("Some important details were invalid and were removed.")

    sender_email = optional_text("sender_email")
    if sender_email and not EMAIL_PATTERN.fullmatch(sender_email):
        issues.append("The extracted sender email is not a valid email address.")
        sender_email = None

    clean = {
        "category": choice("category", CATEGORIES),
        "sender_name": optional_text("sender_name"),
        "sender_email": sender_email,
        "intent": required_text("intent"),
        "important_details": clean_details,
        "evidence_quote": required_text("evidence_quote"),
        "self_reported_certainty": choice("self_reported_certainty", CERTAINTY_LEVELS),
        "uncertainty_reason": optional_text("uncertainty_reason"),
        "suggested_reply": required_text("suggested_reply"),
    }
    return clean, issues
