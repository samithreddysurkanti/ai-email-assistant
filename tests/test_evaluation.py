import json
from collections import Counter

import pytest

from email_assistant.schema import CATEGORIES
from evaluation.evaluate import DATASET, evaluate
from tests.helpers import SAMPLE_EMAIL, FakeAI, ai_json


def test_metrics_are_calculated_correctly():
    dataset = [{"email": SAMPLE_EMAIL, "label": "interested"}] * 4
    ai = FakeAI(
        ai_json(),  # 1: correct, not flagged
        ai_json(category="pricing_inquiry", self_reported_certainty="low"),  # 2: wrong, flagged
        "broken", ai_json(),  # 3: one invalid answer, then correct
        "broken", "broken",  # 4: no usable answer
    )
    results = evaluate(dataset, ai)
    assert results["accuracy"] == 2 / 4
    assert results["human_review_rate"] == 2 / 4
    assert results["invalid_json_rate"] == pytest.approx(3 / 6)
    assert [m["predicted"] for m in results["mistakes"]] == ["pricing_inquiry", None]


def test_dataset_is_balanced_and_uses_known_labels():
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    counts = Counter(item["label"] for item in dataset)
    assert set(counts) == set(CATEGORIES)
    assert len(set(counts.values())) == 1
    assert len({item["email"] for item in dataset}) == len(dataset)
