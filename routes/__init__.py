"""Blueprint registration package for CleanCity routes."""

from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.complaints import complaints_bp


def register_blueprints(app):
    """Register all application blueprints on the Flask app."""
    app.register_blueprint(auth_bp)
    app.register_blueprint(complaints_bp)
    app.register_blueprint(admin_bp)
