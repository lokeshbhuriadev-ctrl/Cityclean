"""CleanCity Flask application entry point and factory."""

import os

from flask import Flask, flash, redirect, render_template, request
from flask_login import LoginManager

from models import User, db
from routes import register_blueprints
from seed import seed_if_empty

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def create_app(test_config=None):
    """Create and configure the CleanCity Flask application."""
    app = Flask(__name__)

    # Vercel's deployment directory (/var/task) is read-only; only /tmp is writable.
    is_vercel = bool(os.environ.get("VERCEL"))
    writable_root = "/tmp/cleancity" if is_vercel else BASE_DIR
    os.makedirs(writable_root, exist_ok=True)

    database_url = os.environ.get("DATABASE_URL")
    if database_url and database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-cleancity-secret-change-in-prod"),
        SQLALCHEMY_DATABASE_URI=database_url
        or f"sqlite:///{os.path.join(writable_root, 'cleancity.db')}",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        UPLOAD_FOLDER=os.path.join(writable_root, "uploads"),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,  # 5 MB upload cap
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize database and login manager
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to continue."
    login_manager.login_message_category = "info"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register blueprints
    register_blueprints(app)

    # Friendly error handlers
    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, message="Admin access required."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="Page or complaint not found."), 404

    @app.errorhandler(413)
    def file_too_large(_error):
        flash("Uploaded file is too large. Maximum size is 5 MB.", "error")
        return redirect(request.referrer or "/"), 413

    # CLI command: `flask seed`
    @app.cli.command("seed")
    def seed_command():
        """Create database tables and insert sample seed data if empty."""
        db.create_all()
        inserted = seed_if_empty(app.config["UPLOAD_FOLDER"])
        if inserted:
            print("Seeded CleanCity database with sample users, teams, and complaints.")
        else:
            print("Database already contains data; skipped seeding.")

    # Auto-create tables and seed sample data on first run (skip during automated tests)
    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            seed_if_empty(app.config["UPLOAD_FOLDER"])

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
