"""Shared validation, file upload, and access-control helpers."""

from functools import wraps
import math
import os
import uuid

from flask import abort, current_app
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def is_allowed_image(filename):
    """Return True if the filename has a supported image extension."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def save_uploaded_photo(file_storage, prefix="photo"):
    """Validate and save an uploaded image to UPLOAD_FOLDER.

    Returns (saved_filename, error_message).
    """
    if file_storage is None or not file_storage.filename:
        return None, "Please select an image file to upload."

    original_name = secure_filename(file_storage.filename)
    if not original_name or not is_allowed_image(original_name):
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        return None, f"Invalid file type. Allowed image formats: {allowed}."

    # Verify the uploaded stream actually contains data
    file_storage.stream.seek(0, os.SEEK_END)
    size_bytes = file_storage.stream.tell()
    file_storage.stream.seek(0)
    if size_bytes == 0:
        return None, "The uploaded image file is empty."

    max_bytes = current_app.config.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)
    if size_bytes > max_bytes:
        max_mb = round(max_bytes / (1024 * 1024), 1)
        return None, f"Image is too large. Maximum allowed size is {max_mb} MB."

    unique_name = f"{prefix}_{uuid.uuid4().hex[:12]}_{original_name}"
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    file_storage.save(os.path.join(upload_dir, unique_name))
    return unique_name, None


def parse_coordinates(lat_raw, lng_raw):
    """Parse and validate latitude and longitude strings.

    Returns (latitude, longitude, error_message).
    """
    try:
        lat = float(lat_raw)
        lng = float(lng_raw)
    except (TypeError, ValueError):
        return None, None, "Please pick a location on the map or use GPS."

    if not (math.isfinite(lat) and math.isfinite(lng)):
        return None, None, "Coordinates must be valid finite numbers."
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lng <= 180.0):
        return None, None, "Coordinates are out of valid geographic range."

    return round(lat, 6), round(lng, 6), None


def haversine_meters(lat1, lon1, lat2, lon2):
    """Calculate great-circle distance in metres between two GPS coordinates."""
    earth_radius_m = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    return 2.0 * earth_radius_m * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def admin_required(view_func):
    """Decorator that restricts a route to authenticated admin users."""

    @login_required
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped
