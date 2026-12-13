"""Shared test data and a fake AI, so tests are free, fast and repeatable."""

import json

SAMPLE_EMAIL = """From: Maya Lopez <maya@example.com>

Hi team, thanks for reaching out! I would love to join the campaign.
I can deliver 2 Instagram reels in March. Please send the next steps.

Maya Lopez"""

GOOD_RESULT = {
    "category": "interested",
    "sender_name": "Maya Lopez",
    "sender_email": "maya@example.com",
    "intent": "Maya wants to join the campaign.",
    "important_details": ["2 Instagram reels", "Available in March"],
    "evidence_quote": "I would love to join the campaign.",
    "self_reported_certainty": "high",
    "uncertainty_reason": None,
    "suggested_reply": "Hi Maya,\n\nThank you! We will share the next steps.\n\nBest regards",
}


def ai_json(**changes):
    """A good AI answer as JSON text, with any fields overridden."""
    return json.dumps({**GOOD_RESULT, **changes})


class FakeAI:
    """Returns prepared answers in order. An Exception in the list is raised."""

    label = "fake"

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = 0

    def generate(self, email_text):
        self.calls += 1
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer
