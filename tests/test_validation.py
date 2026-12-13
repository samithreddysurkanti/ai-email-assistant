import json

import pytest

from email_assistant.schema import CATEGORIES, RESPONSE_SCHEMA
from email_assistant.validation import InvalidAIResponse, validate_response
from tests.helpers import GOOD_RESULT, ai_json


def test_good_response_has_no_issues():
    data, issues = validate_response(ai_json())
    assert data == GOOD_RESULT
    assert issues == []


@pytest.mark.parametrize("category", CATEGORIES)
def test_every_category_is_accepted(category):
    data, issues = validate_response(ai_json(category=category))
    assert data["category"] == category
    assert issues == []


@pytest.mark.parametrize("raw", ["", "not json", '{"category": "inter', "[]", '"text"', "null", None])
def test_unusable_response_is_rejected(raw):
    with pytest.raises(InvalidAIResponse):
        validate_response(raw)


@pytest.mark.parametrize("field", RESPONSE_SCHEMA["required"])
def test_each_missing_field_is_reported(field):
    incomplete = {k: v for k, v in GOOD_RESULT.items() if k != field}
    data, issues = validate_response(json.dumps(incomplete))
    assert field in data  # Still present, so the rest of the app will not crash.
    assert any(field in issue for issue in issues)


@pytest.mark.parametrize("bad", ["spam", "", 5, None, ["interested"]])
def test_unknown_category_is_not_guessed(bad):
    data, issues = validate_response(ai_json(category=bad))
    assert data["category"] is None
    assert len(issues) == 1


def test_null_sender_is_allowed():
    data, issues = validate_response(ai_json(sender_name=None, sender_email=None))
    assert data["sender_email"] is None
    assert issues == []


def test_malformed_email_address_is_removed():
    data, issues = validate_response(ai_json(sender_email="maya at example"))
    assert data["sender_email"] is None
    assert len(issues) == 1


def test_invalid_details_are_removed():
    data, issues = validate_response(ai_json(important_details=["March", 7, None]))
    assert data["important_details"] == ["March"]
    assert len(issues) == 1
