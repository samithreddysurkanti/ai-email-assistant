"""Tests the website the way a browser uses it: pages and forms."""

import re

import pytest

from email_assistant import create_app, database
from email_assistant.ai_client import AIServiceError
from tests.helpers import SAMPLE_EMAIL, FakeAI, ai_json


@pytest.fixture
def make_app(tmp_path):
    def build(*answers, **overrides):
        settings = {
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "AI_MODE": "openai",
            "DATABASE": str(tmp_path / "test.db"),
            "LOG_FILE": str(tmp_path / "test.log"),
            "EVALUATION_FILE": str(tmp_path / "results.json"),
            **overrides,
        }
        return create_app(settings, FakeAI(*answers))

    return build


def submit(client, text=SAMPLE_EMAIL):
    return client.post("/emails", data={"email_text": text}, follow_redirects=True)


def status_of(app):
    return database.get_email(app.config["DATABASE"], 1)["status"]


def test_full_workflow_from_paste_to_approval(make_app):
    app = make_app(ai_json())
    client = app.test_client()
    assert "No emails yet" in client.get("/").text

    page = submit(client).text
    assert "Maya wants to join the campaign." in page
    assert status_of(app) == "draft_ready"

    page = client.post(
        "/emails/1/approve",
        data={"category": "interested", "reply": "Edited reply"},
        follow_redirects=True,
    ).text
    assert "Nothing was sent" in page
    assert "Edited reply" in page
    assert status_of(app) == "approved"
    assert "Maya Lopez" in client.get("/").text


def test_review_reasons_are_shown(make_app):
    page = submit(make_app(ai_json(sender_name="John Smith")).test_client()).text
    assert "Needs review" in page
    assert "sender name does not appear" in page


def test_placeholder_blocks_approval(make_app):
    app = make_app(ai_json())
    client = app.test_client()
    submit(client)
    page = client.post(
        "/emails/1/approve",
        data={"category": "interested", "reply": "We pay [ADD BUDGET]"},
        follow_redirects=True,
    ).text
    assert "Fill in these blanks" in page
    assert status_of(app) == "draft_ready"


def test_ai_failure_shows_message_and_retry_works(make_app):
    app = make_app(AIServiceError("Could not connect to OpenAI."), ai_json())
    client = app.test_client()
    page = submit(client).text
    assert "Could not connect to OpenAI." in page
    assert "Try again" in page
    client.post("/emails/1/retry")
    assert status_of(app) == "draft_ready"


def test_empty_email_shows_an_error(make_app):
    response = submit(make_app().test_client(), "  ")
    assert response.status_code == 400
    assert "Please paste an email first." in response.text


def test_email_html_is_displayed_as_text_not_run(make_app):
    attack = "<script>alert('hi')</script> " + SAMPLE_EMAIL
    client = make_app(ai_json(suggested_reply="</textarea><script>bad()</script>")).test_client()
    page = submit(client, attack).text + client.get("/").text
    assert "<script>alert" not in page
    assert "<script>bad" not in page


def test_opening_an_action_link_changes_nothing(make_app):
    app = make_app(ai_json())
    client = app.test_client()
    submit(client)
    assert client.get("/emails/1/approve").status_code == 405
    assert status_of(app) == "draft_ready"


def test_unknown_pages_and_actions(make_app):
    client = make_app(ai_json()).test_client()
    submit(client)
    assert client.get("/emails/999").status_code == 404
    assert client.post("/emails/999/approve").status_code == 404
    assert client.post("/emails/1/send").status_code == 404


def test_forms_require_a_csrf_token(make_app):
    app = make_app(ai_json(), WTF_CSRF_ENABLED=True)
    client = app.test_client()
    assert "That form expired" in submit(client).text
    assert database.list_emails(app.config["DATABASE"]) == []

    token = re.search(r'name="csrf_token" value="([^"]+)"', client.get("/").text).group(1)
    client.post("/emails", data={"email_text": SAMPLE_EMAIL, "csrf_token": token})
    assert status_of(app) == "draft_ready"


def test_logs_do_not_contain_email_content(make_app, tmp_path):
    submit(make_app(ai_json()).test_client())
    log = (tmp_path / "test.log").read_text(encoding="utf-8")
    assert "Email 1 processed" in log
    assert "maya@example.com" not in log
    assert "Instagram" not in log


def test_demo_mode_is_clearly_labeled(make_app):
    assert "not AI" in make_app(AI_MODE="demo").test_client().get("/").text
    assert "Demo mode" not in make_app().test_client().get("/").text


def test_quality_page_without_results(make_app):
    assert "No evaluation yet" in make_app().test_client().get("/quality").text
