"""Authentication routes: register, login, and logout."""

from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from models import User, db

auth_bp = Blueprint("auth", __name__)


def _is_safe_next_url(target):
    """Prevent open redirects by allowing only local relative paths."""
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == "" and target.startswith("/")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new citizen account."""
    if current_user.is_authenticated:
        return redirect(url_for("complaints.index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("All fields are required to create an account.", "error")
            return render_template("register.html", name=name, email=email), 400

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("register.html", name=name, email=email), 400

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html", name=name, email=email), 400

        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
            return render_template("register.html", name=name, email=email), 400

        user = User(name=name, email=email, role="citizen")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash(f"Welcome to CleanCity, {user.name}!", "success")
        return redirect(url_for("complaints.index"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Log in an existing citizen or admin user."""
    if current_user.is_authenticated:
        return redirect(url_for("complaints.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if user is None or not user.check_password(password):
            flash("Invalid email or password.", "error")
            return render_template("login.html", email=email), 401

        login_user(user)
        flash(f"Signed in as {user.name}.", "success")

        next_page = request.args.get("next")
        if _is_safe_next_url(next_page):
            return redirect(next_page)

        if user.is_admin:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("complaints.index"))

    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Sign out the current user."""
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("complaints.index"))
