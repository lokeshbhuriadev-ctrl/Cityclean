"""Public and citizen routes: map view, complaint form, details, and My Complaints."""

from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required

from models import COMPLAINT_STATUSES, Complaint, db
from routes.helpers import haversine_meters, parse_coordinates, save_uploaded_photo

complaints_bp = Blueprint("complaints", __name__)


@complaints_bp.route("/")
def index():
    """Home page showing the interactive complaint map and summary counters."""
    status_filter = request.args.get("status", "All")
    query = Complaint.query.order_by(Complaint.created_at.desc())
    if status_filter in COMPLAINT_STATUSES:
        query = query.filter_by(status=status_filter)

    complaints = query.all()
    all_complaints = Complaint.query.all()
    stats = {
        "total": len(all_complaints),
        "reported": sum(1 for c in all_complaints if c.status == "Reported"),
        "assigned": sum(1 for c in all_complaints if c.status == "Assigned"),
        "cleaned": sum(1 for c in all_complaints if c.status == "Cleaned"),
    }

    return render_template(
        "index.html",
        complaints=complaints,
        map_complaints=[c.to_map_dict() for c in complaints],
        stats=stats,
        active_status=status_filter,
    )


@complaints_bp.route("/api/complaints")
def api_complaints():
    """JSON endpoint returning complaints for dynamic map filtering."""
    status_filter = request.args.get("status", "All")
    query = Complaint.query.order_by(Complaint.created_at.desc())
    if status_filter in COMPLAINT_STATUSES:
        query = query.filter_by(status=status_filter)
    return jsonify([c.to_map_dict() for c in query.all()])


@complaints_bp.route("/report", methods=["GET", "POST"])
@login_required
def report():
    """Submit a new road garbage complaint with photo and map/GPS location."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        lat_raw = request.form.get("latitude", "").strip()
        lng_raw = request.form.get("longitude", "").strip()
        photo = request.files.get("before_photo")

        form_data = {
            "title": title,
            "description": description,
            "latitude": lat_raw,
            "longitude": lng_raw,
        }

        if not title or not description:
            flash("Please provide both a title and a description.", "error")
            return render_template("report.html", form=form_data), 400

        if len(title) > 150:
            flash("Title must be 150 characters or fewer.", "error")
            return render_template("report.html", form=form_data), 400

        lat, lng, coord_error = parse_coordinates(lat_raw, lng_raw)
        if coord_error:
            flash(coord_error, "error")
            return render_template("report.html", form=form_data), 400

        saved_photo, file_error = save_uploaded_photo(photo, prefix="before")
        if file_error:
            flash(file_error, "error")
            return render_template("report.html", form=form_data), 400

        # Check for nearby open complaints within 50 metres so users are aware
        nearby_open = False
        open_complaints = Complaint.query.filter(Complaint.status != "Cleaned").all()
        for existing in open_complaints:
            if haversine_meters(lat, lng, existing.latitude, existing.longitude) <= 50.0:
                nearby_open = True
                break

        complaint = Complaint(
            user_id=current_user.id,
            title=title,
            description=description,
            latitude=lat,
            longitude=lng,
            before_photo=saved_photo,
            status="Reported",
        )
        db.session.add(complaint)
        db.session.commit()

        if nearby_open:
            flash(
                "Complaint submitted! Note: there is already an open report within 50 metres of this spot.",
                "info",
            )
        else:
            flash("Complaint submitted! Thank you for helping keep the city clean.", "success")

        return redirect(url_for("complaints.complaint_detail", complaint_id=complaint.id))

    return render_template("report.html", form={})


@complaints_bp.route("/my-complaints")
@login_required
def my_complaints():
    """Citizen view listing all reports submitted by the logged-in user."""
    reports = (
        Complaint.query.filter_by(user_id=current_user.id)
        .order_by(Complaint.created_at.desc())
        .all()
    )
    return render_template("my_complaints.html", complaints=reports)


@complaints_bp.route("/complaints/<int:complaint_id>")
def complaint_detail(complaint_id):
    """Detailed view of a single complaint with map pin and before/after photos."""
    complaint = db.get_or_404(Complaint, complaint_id)
    return render_template("complaint_detail.html", complaint=complaint)


@complaints_bp.route("/uploads/<path:filename>")
def uploaded_file(filename):
    """Serve uploaded before/after photos safely from UPLOAD_FOLDER."""
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)
