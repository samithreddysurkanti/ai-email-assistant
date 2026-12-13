import pytest

from email_assistant import database, service
from email_assistant.ai_client import AIServiceError
from email_assistant.validation import InvalidAIResponse
from tests.helpers import SAMPLE_EMAIL, FakeAI, ai_json


@pytest.fixture
def db(tmp_path):
    path = str(tmp_path / "test.db")
    database.init_db(path)
    return path


def submit(db, *answers):
    email_id = service.submit_email(db, FakeAI(*answers), SAMPLE_EMAIL)
    return database.get_email(db, email_id)


def test_clean_email_is_saved_but_not_approved(db):
    email = submit(db, ai_json())
    assert email["status"] == "draft_ready"
    assert email["original_email"] == SAMPLE_EMAIL
    assert email["ai_category"] == "interested"
    assert email["ai_result"]["sender_name"] == "Maya Lopez"
    assert email["final_reply"] == email["ai_reply"]


def test_uncertain_email_needs_review(db):
    email = submit(db, ai_json(self_reported_certainty="low"))
    assert email["status"] == "needs_review"
    assert email["review_reasons"]


def test_invalid_json_is_retried_once():
    ai = FakeAI("broken", ai_json())
    analysis = service.analyze_email(SAMPLE_EMAIL, ai)
    assert analysis["invalid_json_count"] == 1
    assert ai.calls == 2


def test_gives_up_after_two_invalid_answers():
    ai = FakeAI("broken", "still broken", ai_json())
    with pytest.raises(InvalidAIResponse):
        service.analyze_email(SAMPLE_EMAIL, ai)
    assert ai.calls == 2


@pytest.mark.parametrize("answers", [["bad", "bad"], [AIServiceError("No connection")]])
def test_failure_keeps_the_email_and_can_be_retried(db, answers):
    email = submit(db, *answers)
    assert email["status"] == "failed"
    assert email["original_email"] == SAMPLE_EMAIL
    assert email["error_message"]

    service.retry_email(db, FakeAI(ai_json()), email["id"])
    email = database.get_email(db, email["id"])
    assert email["status"] == "draft_ready"
    assert email["error_message"] is None


@pytest.mark.parametrize("text", ["", "   \n", "x" * 10_001])
def test_bad_input_is_rejected_before_calling_the_ai(db, text):
    ai = FakeAI()
    with pytest.raises(service.WorkflowError):
        service.submit_email(db, ai, text)
    assert ai.calls == 0
    assert database.list_emails(db) == []


def test_approval_keeps_both_ai_and_human_versions(db):
    email = submit(db, ai_json())
    service.approve_email(db, email["id"], "general_inquiry", "My own reply")
    email = database.get_email(db, email["id"])
    assert email["status"] == "approved"
    assert (email["ai_category"], email["final_category"]) == ("interested", "general_inquiry")
    assert email["ai_reply"] != email["final_reply"] == "My own reply"


@pytest.mark.parametrize(
    "category, reply",
    [("", "Hello"), ("spam", "Hello"), ("interested", "  "), ("interested", "We pay [ADD BUDGET]")],
)
def test_incomplete_draft_cannot_be_approved(db, category, reply):
    email = submit(db, ai_json())
    with pytest.raises(service.WorkflowError):
        service.approve_email(db, email["id"], category, reply)
    assert database.get_email(db, email["id"])["status"] == "draft_ready"


def test_failed_email_cannot_be_approved(db):
    email = submit(db, "bad", "bad")
    with pytest.raises(service.WorkflowError):
        service.approve_email(db, email["id"], "interested", "Hello")


def test_closed_draft_must_be_reopened_before_editing(db):
    email = submit(db, ai_json())
    service.reject_email(db, email["id"])
    with pytest.raises(service.WorkflowError):
        service.save_draft(db, email["id"], "interested", "Changed")
    service.reopen_email(db, email["id"])
    service.save_draft(db, email["id"], "interested", "Changed")
    assert database.get_email(db, email["id"])["final_reply"] == "Changed"


def test_unknown_email_is_reported(db):
    with pytest.raises(service.WorkflowError, match="does not exist"):
        service.reject_email(db, 999)


def test_database_refuses_unknown_columns(db):
    with pytest.raises(ValueError):
        database.update_email(db, 1, **{"status = 'approved' --": "x"})
