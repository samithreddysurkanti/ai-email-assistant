"""All SQLite code. Each function opens a connection, does one job, and closes it.

The "?" marks in the SQL keep user text separate from the commands, which
prevents SQL injection.
"""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

# ai_* columns keep what the AI suggested; final_* columns hold the human's version.
CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS emails (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL,
    original_email  TEXT NOT NULL,
    status          TEXT NOT NULL
        CHECK (status IN ('processing', 'failed', 'needs_review', 'draft_ready', 'approved', 'rejected')),
    ai_label        TEXT,
    ai_category     TEXT,
    ai_reply        TEXT,
    ai_result       TEXT,
    review_reasons  TEXT NOT NULL DEFAULT '[]',
    final_category  TEXT,
    final_reply     TEXT,
    error_message   TEXT
)
"""

UPDATABLE = {
    "status", "ai_label", "ai_category", "ai_reply", "ai_result",
    "review_reasons", "final_category", "final_reply", "error_message",
}


def _connect(path):
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row  # Lets us read columns by name.
    return connection


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _to_dict(row):
    """Turn a database row into a dictionary, decoding the JSON columns."""
    if row is None:
        return None
    email = dict(row)
    email["review_reasons"] = json.loads(email["review_reasons"])
    email["ai_result"] = json.loads(email["ai_result"]) if email["ai_result"] else None
    return email


def init_db(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(_connect(path)) as db, db:
        db.execute(CREATE_TABLE)


def add_email(path, email_text):
    """Save a new email BEFORE calling the AI, so a crash never loses it."""
    with closing(_connect(path)) as db, db:
        cursor = db.execute(
            "INSERT INTO emails (created_at, updated_at, original_email, status)"
            " VALUES (?, ?, ?, 'processing')",
            (_now(), _now(), email_text),
        )
        return cursor.lastrowid


def update_email(path, email_id, **changes):
    """Update the named columns of one email."""
    unknown = set(changes) - UPDATABLE
    if unknown:
        raise ValueError(f"Cannot update columns: {sorted(unknown)}")
    for column in ("review_reasons", "ai_result"):
        if column in changes:
            changes[column] = json.dumps(changes[column])
    # Column names come only from UPDATABLE above, never from user input.
    assignments = ", ".join(f"{column} = ?" for column in changes)
    with closing(_connect(path)) as db, db:
        db.execute(
            f"UPDATE emails SET {assignments}, updated_at = ? WHERE id = ?",
            (*changes.values(), _now(), email_id),
        )


def get_email(path, email_id):
    with closing(_connect(path)) as db:
        return _to_dict(db.execute("SELECT * FROM emails WHERE id = ?", (email_id,)).fetchone())


def list_emails(path):
    with closing(_connect(path)) as db:
        rows = db.execute("SELECT * FROM emails ORDER BY id DESC").fetchall()
        return [_to_dict(row) for row in rows]
