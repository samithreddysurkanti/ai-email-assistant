"""The main workflow. Connects the AI, validation, review rules and database.

Status flow:
    processing -> needs_review or draft_ready -> approved or rejected
    processing -> failed -> (try again)
Only a human action can lead to "approved". Nothing here sends email.
"""

import logging

from . import database
from .ai_client import AIServiceError
from .config import MAX_EMAIL_LENGTH
from .review import find_placeholders, find_review_reasons
from .schema import CATEGORIES
from .validation import InvalidAIResponse, validate_response

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2
OPEN_STATUSES = ("needs_review", "draft_ready")  # A human may still edit these.


class WorkflowError(Exception):
    """The requested action is not allowed. The message is safe to show users."""


def analyze_email(email_text, ai_client):
    """Ask the AI, validate the answer, and list reasons for review.

    Unreadable JSON is retried once. Does not touch the database, so the
    evaluation script can reuse exactly the same logic as the app.
    """
    invalid_json_count = 0
    while True:
        raw_text = ai_client.generate(email_text)
        try:
            result, issues = validate_response(raw_text)
            break
        except InvalidAIResponse as error:
            invalid_json_count += 1
            logger.warning("Invalid AI response, attempt %s: %s", invalid_json_count, error)
            if invalid_json_count >= MAX_ATTEMPTS:
                raise
    return {
        "result": result,
        "review_reasons": find_review_reasons(email_text, result, issues),
        "invalid_json_count": invalid_json_count,
    }


def submit_email(db_path, ai_client, email_text):
    """Check and save a pasted email, then process it. Returns its ID."""
    email_text = email_text.strip()
    if not email_text:
        raise WorkflowError("Please paste an email first.")
    if len(email_text) > MAX_EMAIL_LENGTH:
        raise WorkflowError(f"The email is too long. The limit is {MAX_EMAIL_LENGTH:,} characters.")
    email_id = database.add_email(db_path, email_text)
    _process(db_path, ai_client, email_id, email_text)
    return email_id


def retry_email(db_path, ai_client, email_id):
    """Process a failed (or interrupted) email again."""
    email = _get_or_error(db_path, email_id)
    if email["status"] not in ("failed", "processing"):
        raise WorkflowError("Only emails that failed can be tried again.")
    _process(db_path, ai_client, email_id, email["original_email"])


def _process(db_path, ai_client, email_id, email_text):
    """Analyze one saved email and store the outcome, good or bad."""
    try:
        analysis = analyze_email(email_text, ai_client)
    except (AIServiceError, InvalidAIResponse) as error:
        message = str(error)
        if isinstance(error, InvalidAIResponse):
            message += " Try again, or handle this email manually."
        database.update_email(
            db_path, email_id, status="failed", ai_label=ai_client.label, error_message=message
        )
        logger.error("Email %s failed: %s", email_id, type(error).__name__)
        return

    result = analysis["result"]
    status = "needs_review" if analysis["review_reasons"] else "draft_ready"
    database.update_email(
        db_path,
        email_id,
        status=status,
        ai_label=ai_client.label,
        ai_category=result["category"],
        ai_reply=result["suggested_reply"],
        ai_result=result,
        review_reasons=analysis["review_reasons"],
        final_category=result["category"],
        final_reply=result["suggested_reply"],
        error_message=None,
    )
    # Log IDs and outcomes only, never the private content of the email.
    logger.info("Email %s processed: status=%s", email_id, status)


def save_draft(db_path, email_id, category, reply):
    """Store a human's edits without approving them."""
    _require_open(db_path, email_id)
    if category and category not in CATEGORIES:
        raise WorkflowError("Please choose a valid category.")
    database.update_email(
        db_path, email_id, final_category=category or None, final_reply=reply.strip()
    )


def approve_email(db_path, email_id, category, reply):
    """Record that a human checked the draft. This does NOT send anything."""
    save_draft(db_path, email_id, category, reply)
    if not category:
        raise WorkflowError("Your draft was saved. Choose a category before approving.")
    if not reply.strip():
        raise WorkflowError("Your draft was saved. Write a reply before approving.")
    placeholders = find_placeholders(reply)
    if placeholders:
        raise WorkflowError(
            f"Your draft was saved. Fill in these blanks before approving: {', '.join(placeholders)}."
        )
    database.update_email(db_path, email_id, status="approved")
    logger.info("Email %s approved by a human", email_id)


def reject_email(db_path, email_id):
    """Record that a human decided not to use this draft."""
    _require_open(db_path, email_id)
    database.update_email(db_path, email_id, status="rejected")
    logger.info("Email %s rejected by a human", email_id)


def reopen_email(db_path, email_id):
    """Undo an approval or rejection so the draft can be edited again."""
    email = _get_or_error(db_path, email_id)
    if email["status"] not in ("approved", "rejected"):
        raise WorkflowError("Only approved or rejected drafts can be reopened.")
    database.update_email(db_path, email_id, status="needs_review")


def _get_or_error(db_path, email_id):
    email = database.get_email(db_path, email_id)
    if email is None:
        raise WorkflowError("That email does not exist.")
    return email


def _require_open(db_path, email_id):
    if _get_or_error(db_path, email_id)["status"] not in OPEN_STATUSES:
        raise WorkflowError("This draft is not open for editing.")
