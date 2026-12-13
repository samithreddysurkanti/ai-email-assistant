"""Measure quality on the labeled dataset.

Run from the project folder:  python -m evaluation.evaluate
In openai mode this makes one paid API request per email (more if JSON is invalid).
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from email_assistant.ai_client import AIServiceError, create_ai_client
from email_assistant.config import load_settings
from email_assistant.schema import CATEGORIES
from email_assistant.service import MAX_ATTEMPTS, analyze_email
from email_assistant.validation import InvalidAIResponse

DATASET = Path(__file__).with_name("dataset.json")


def evaluate(dataset, ai_client):
    """Run every email through the app's real logic and calculate the metrics."""
    correct = flagged = invalid_responses = total_responses = 0
    mistakes = []

    for number, item in enumerate(dataset, start=1):
        print(f"\rEvaluating {number}/{len(dataset)}", end="", flush=True)
        try:
            analysis = analyze_email(item["email"], ai_client)
            predicted = analysis["result"]["category"]
            needs_human = bool(analysis["review_reasons"])
            invalid_responses += analysis["invalid_json_count"]
            total_responses += analysis["invalid_json_count"] + 1
        except InvalidAIResponse:
            # No usable answer: counts as wrong, and a human must handle it.
            predicted, needs_human = None, True
            invalid_responses += MAX_ATTEMPTS
            total_responses += MAX_ATTEMPTS

        flagged += needs_human
        if predicted == item["label"]:
            correct += 1
        else:
            mistakes.append(
                {
                    "email": item["email"],
                    "expected": item["label"],
                    "predicted": predicted,
                    "flagged": needs_human,
                }
            )
    print()

    total = len(dataset)
    return {
        "total": total,
        "correct": correct,
        "accuracy": correct / total,
        "invalid_responses": invalid_responses,
        "total_responses": total_responses,
        "invalid_json_rate": invalid_responses / total_responses,
        "flagged": flagged,
        "human_review_rate": flagged / total,
        "mistakes": mistakes,
    }


def main():
    settings = load_settings()
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    client = create_ai_client(settings)
    try:
        results = evaluate(dataset, client)
    except AIServiceError as error:
        # Partial numbers would be misleading, so nothing is saved.
        sys.exit(f"\nEvaluation stopped, no results saved: {error}")

    results["model"] = client.label
    results["is_demo"] = settings["AI_MODE"] == "demo"
    results["run_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    output = Path(settings["EVALUATION_FILE"])
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print(f"Model: {client.label}")
    if results["is_demo"]:
        print("WARNING: demo mode. These numbers do not measure an AI model.")
    print(f"Classification accuracy: {results['accuracy']:.0%} ({results['correct']}/{results['total']})")
    print(f"Invalid JSON rate:       {results['invalid_json_rate']:.0%}"
          f" ({results['invalid_responses']}/{results['total_responses']} responses)")
    print(f"Human review rate:       {results['human_review_rate']:.0%}"
          f" ({results['flagged']}/{results['total']})")
    for mistake in results["mistakes"]:
        expected = CATEGORIES[mistake["expected"]]
        predicted = CATEGORIES.get(mistake["predicted"], "no valid answer")
        print(f"  Wrong: expected {expected}, got {predicted}"
              f" (flagged: {'yes' if mistake['flagged'] else 'NO'})")


if __name__ == "__main__":
    main()
