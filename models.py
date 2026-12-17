"""Database models for CleanCity using Flask-SQLAlchemy and Flask-Login."""

from datetime import datetime, timezone

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

# Shared SQLAlchemy instance initialized in app.py
db = SQLAlchemy()

# Allowed complaint workflow statuses in order
COMPLAINT_STATUSES = ("Reported", "Assigned", "Cleaned")


def utc_now():
    """Return the current UTC timestamp (naive UTC for SQLite compatibility)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Registered user account (either a 'citizen' or an 'admin')."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="citizen")

    # One user can submit many complaints
    complaints = db.relationship("Complaint", back_populates="author", lazy=True)

    def set_password(self, raw_password):
        """Hash and store a plain-text password securely."""
        # pbkdf2:sha256 works reliably across all OpenSSL/LibreSSL Python builds
        self.password_hash = generate_password_hash(raw_password, method="pbkdf2:sha256")

    def check_password(self, raw_password):
        """Verify a plain-text password against the stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_admin(self):
        """Convenience check for admin role."""
        return self.role == "admin"

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


class Team(db.Model):
    """Municipal waste collection team assigned to clean reported spots."""

    __tablename__ = "teams"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    area = db.Column(db.String(120), nullable=False)

    # One team can handle many complaints
    complaints = db.relationship("Complaint", back_populates="team", lazy=True)

    def __repr__(self):
        return f"<Team {self.name} - {self.area}>"


class Complaint(db.Model):
    """Garbage report submitted by a citizen with location and before/after photos."""

    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    before_photo = db.Column(db.String(255), nullable=False)
    after_photo = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Reported", index=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    resolved_at = db.Column(db.DateTime, nullable=True)

    author = db.relationship("User", back_populates="complaints")
    team = db.relationship("Team", back_populates="complaints")

    def to_map_dict(self):
        """Serialize complaint fields needed for map markers and popups."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "status": self.status,
            "before_photo": self.before_photo,
            "after_photo": self.after_photo,
            "team_name": self.team.name if self.team else None,
            "author_name": self.author.name if self.author else "Citizen",
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M"),
            "resolved_at": (
                self.resolved_at.strftime("%Y-%m-%d %H:%M") if self.resolved_at else None
            ),
        }

    def __repr__(self):
        return f"<Complaint #{self.id} {self.title!r} [{self.status}]>"
