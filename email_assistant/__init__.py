"""Builds the Flask application."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask, flash, redirect, render_template, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

from . import database
from .ai_client import create_ai_client
from .config import load_settings
from .routes import pages


def setup_logging(log_file):
    """Write logs to the console and to a file that cannot grow forever."""
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    logger = logging.getLogger("email_assistant")
    logger.setLevel(logging.INFO)
    for handler in list(logger.handlers):  # Avoid duplicates if called twice.
        logger.removeHandler(handler)
        handler.close()
    for handler in (
        logging.StreamHandler(),
        RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=3, encoding="utf-8"),
    ):
        handler.setFormatter(formatter)
        logger.addHandler(handler)


def create_app(overrides=None, ai_client=None):
    """Create the app. Tests pass temporary settings and a fake AI client."""
    app = Flask(__name__)
    app.config.update(load_settings())
    app.config.update(overrides or {})

    setup_logging(app.config["LOG_FILE"])
    database.init_db(app.config["DATABASE"])
    app.extensions["ai_client"] = ai_client or create_ai_client(app.config)

    # Blocks other websites from submitting our forms behind the user's back.
    CSRFProtect(app)
    app.register_blueprint(pages)

    @app.errorhandler(CSRFError)
    def expired_form(error):
        flash("That form expired. Please try again.", "error")
        return redirect(url_for("pages.dashboard"))

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", message="We could not find that page."), 404

    @app.errorhandler(500)
    def server_error(error):
        # Flask writes the full error to the console; users see a short message.
        logging.getLogger(__name__).error("Unexpected error", exc_info=error.original_exception)
        return render_template("error.html", message="Something went wrong. See logs/app.log."), 500

    return app
