"""The contract between our app and the AI: which JSON fields we expect back."""

CATEGORIES = {
    "interested": "Interested",
    "not_interested": "Not interested",
    "pricing_inquiry": "Pricing inquiry",
    "collaboration_request": "Collaboration request",
    "general_inquiry": "General inquiry",
}

# How sure the model SAYS it is. This is an opinion, not a measured probability.
CERTAINTY_LEVELS = ("high", "medium", "low")

# JSON Schema sent to OpenAI. "strict" mode requires every property to be listed
# in "required" and additionalProperties to be False.
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": list(CATEGORIES)},
        "sender_name": {"type": ["string", "null"]},
        "sender_email": {"type": ["string", "null"]},
        "intent": {
            "type": "string",
            "description": "One sentence: what the sender wants.",
        },
        "important_details": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Short facts stated in the email: dates, rates, platforms, questions.",
        },
        "evidence_quote": {
            "type": "string",
            "description": "Short passage copied word for word from the email that supports the category.",
        },
        "self_reported_certainty": {"type": "string", "enum": list(CERTAINTY_LEVELS)},
        "uncertainty_reason": {
            "type": ["string", "null"],
            "description": "What is ambiguous, or null if nothing is.",
        },
        "suggested_reply": {"type": "string"},
    },
    "required": [
        "category",
        "sender_name",
        "sender_email",
        "intent",
        "important_details",
        "evidence_quote",
        "self_reported_certainty",
        "uncertainty_reason",
        "suggested_reply",
    ],
    "additionalProperties": False,
}
