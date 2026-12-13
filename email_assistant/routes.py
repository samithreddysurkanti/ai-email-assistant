"""Web pages. Each function receives a browser request and returns a page.

Real decisions live in service.py; these functions stay short.
"""

import json
from pathlib import Path

from flask import (
    Blueprint, abort, current_app, flash, redirect, render_template, request, url_for,
)

from . import database, service
from .config import MAX_EMAIL_LENGTH
from .schema import CATEGORIES

pages = Blueprint("pages", __name__)

STATUSES = {
    "needs_review": "Needs review",
    "draft_ready": "Draft ready",
    "approved": "Approved",
    "rejected": "Rejected",
    "failed": "Failed",
    "processing": "Processing",
}


def _db():
    return current_app.config["DATABASE"]


def _ai():
    return current_app.extensions["ai_client"]


@pages.app_context_processor
def shared_template_values():
    """Values every HTML template can use."""
    return {
        "categories": CATEGORIES,
        "statuses": STATUSES,
        "demo_mode": current_app.config["AI_MODE"] == "demo",
    }


def _render_dashboard(draft_text=""):
    emails = database.list_emails(_db())
    counts = {s: sum(e["status"] == s for e in emails) for s in STATUSES}
    return render_template(
        "dashboard.html",
        emails=emails,
        counts=counts,
        draft_text=draft_text,
        max_length=MAX_EMAIL_LENGTH,
    )


@pages.get("/")
def dashboard():
    return _render_dashboard()


@pages.post("/emails")
def submit():
    text = request.form.get("email_text", "")
    try:
        email_id = service.submit_email(_db(), _ai(), text)
    except service.WorkflowError as error:
        flash(str(error), "error")
        return _render_dashboard(draft_text=text), 400  # Keep what the user pasted.
    return redirect(url_for("pages.detail", email_id=email_id))


@pages.get("/emails/<int:email_id>")
def detail(email_id):
    email = database.get_email(_db(), email_id)
    if email is None:
        abort(404)
    return render_template("detail.html", email=email)


@pages.post("/emails/<int:email_id>/<action>")
def act(email_id, action):
    """Handle the buttons on the detail page."""
    if database.get_email(_db(), email_id) is None:
        abort(404)
    category = request.form.get("category", "")
    reply = request.form.get("reply", "")
    try:
        if action == "save":
            service.save_draft(_db(), email_id, category, reply)
            flash("Draft saved.", "success")
        elif action == "approve":
            service.approve_email(_db(), email_id, category, reply)
            flash("Draft approved. Nothing was sent: copy the reply into your email app.", "success")
        elif action == "reject":
            service.reject_email(_db(), email_id)
            flash("Draft rejected.", "success")
        elif action == "reopen":
            service.reopen_email(_db(), email_id)
            flash("Draft reopened for editing.", "success")
        elif action == "retry":
            service.retry_email(_db(), _ai(), email_id)
        else:
            abort(404)
    except service.WorkflowError as error:
        flash(str(error), "error")
    return redirect(url_for("pages.detail", email_id=email_id))


@pages.get("/quality")
def quality():
    """Show the latest results saved by evaluation/evaluate.py, if any."""
    path = Path(current_app.config["EVALUATION_FILE"])
    results = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    return render_template("quality.html", results=results)
