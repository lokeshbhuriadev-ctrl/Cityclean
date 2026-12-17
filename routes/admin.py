"""Admin dashboard routes: view/filter complaints, assign teams, mark cleaned."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from models import COMPLAINT_STATUSES, Complaint, Team, db, utc_now
from routes.helpers import admin_required, save_uploaded_photo

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def dashboard():
    """Admin dashboard listing all complaints with status filters and team assignment."""
    status_filter = request.args.get("status", "All")
    query = Complaint.query.order_by(Complaint.created_at.desc())
    if status_filter in COMPLAINT_STATUSES:
        query = query.filter_by(status=status_filter)

    complaints = query.all()
    teams = Team.query.order_by(Team.name.asc()).all()

    all_complaints = Complaint.query.all()
    counts = {
        "All": len(all_complaints),
        "Reported": sum(1 for c in all_complaints if c.status == "Reported"),
        "Assigned": sum(1 for c in all_complaints if c.status == "Assigned"),
        "Cleaned": sum(1 for c in all_complaints if c.status == "Cleaned"),
    }

    return render_template(
        "admin.html",
        complaints=complaints,
        teams=teams,
        counts=counts,
        active_status=status_filter,
    )


@admin_bp.route("/complaints/<int:complaint_id>/assign", methods=["POST"])
@admin_required
def assign_team(complaint_id):
    """Assign a collection team to a complaint and move status to 'Assigned'."""
    complaint = db.get_or_404(Complaint, complaint_id)
    team_id = request.form.get("team_id", type=int)

    if not team_id:
        flash("Please choose a collection team to assign.", "error")
        return redirect(url_for("admin.dashboard"))

    team = db.session.get(Team, team_id)
    if team is None:
        flash("Selected collection team was not found.", "error")
        return redirect(url_for("admin.dashboard"))

    if complaint.status == "Cleaned":
        flash("This complaint is already marked as Cleaned.", "info")
        return redirect(url_for("admin.dashboard"))

    complaint.team_id = team.id
    complaint.status = "Assigned"
    db.session.commit()

    flash(f"Complaint #{complaint.id} assigned to {team.name}.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/complaints/<int:complaint_id>/clean", methods=["POST"])
@admin_required
def mark_cleaned(complaint_id):
    """Upload proof 'after' photo and mark the complaint as 'Cleaned'."""
    complaint = db.get_or_404(Complaint, complaint_id)

    if complaint.team_id is None:
        flash("Please assign a collection team before marking a complaint Cleaned.", "error")
        return redirect(url_for("admin.dashboard"))

    after_photo = request.files.get("after_photo")
    saved_photo, file_error = save_uploaded_photo(after_photo, prefix="after")
    if file_error:
        flash(f"After photo required: {file_error}", "error")
        return redirect(url_for("admin.dashboard"))

    complaint.after_photo = saved_photo
    complaint.status = "Cleaned"
    complaint.resolved_at = utc_now()
    db.session.commit()

    flash(f"Complaint #{complaint.id} marked as Cleaned with proof photo!", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/teams", methods=["POST"])
@admin_required
def create_team():
    """Create a new municipal collection team."""
    name = request.form.get("name", "").strip()
    area = request.form.get("area", "").strip()

    if not name or not area:
        flash("Both team name and service area are required.", "error")
        return redirect(url_for("admin.dashboard"))

    if Team.query.filter_by(name=name).first():
        flash(f"A team named '{name}' already exists.", "error")
        return redirect(url_for("admin.dashboard"))

    db.session.add(Team(name=name, area=area))
    db.session.commit()
    flash(f"Collection team '{name}' added.", "success")
    return redirect(url_for("admin.dashboard"))
