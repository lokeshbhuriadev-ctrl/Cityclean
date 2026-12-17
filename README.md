# CleanCity – Smart Garbage Management

CleanCity is a community-driven web application built with **Python, Flask, SQLite (SQLAlchemy), Leaflet.js, and OpenStreetMap**. Citizens can report garbage on roads with a photo and GPS/map location, municipal admins can dispatch collection teams, and everyone can track progress through to verified **"After" photo proof**.

---

## Core Features

1. **Interactive Complaint Map (`/`)**
   - Displays all reported garbage spots on an OpenStreetMap layer using **Leaflet.js** (no API key required).
   - Color-coded status markers: **Red** (`Reported`), **Amber** (`Assigned`), **Green** (`Cleaned`).
   - Filterable by status with live summary counters and photo popups.

2. **Citizen Complaint Submission (`/report`)**
   - Form with title, description, validated photo upload (`png`, `jpg`, `jpeg`, `gif`, `webp`, max 5 MB), and interactive location picker.
   - Supports clicking directly on the map or capturing browser GPS coordinates (`navigator.geolocation`).
   - Alerts citizens if an open report already exists within 50 metres.

3. **Role-Based Authentication (`/login`, `/register`)**
   - Powered by **Flask-Login** with hashed passwords (`werkzeug.security`) and two roles: `citizen` and `admin`.
   - Admin routes are protected by `@admin_required` (returns HTTP 403 for non-admins).

4. **Admin Dispatch Dashboard (`/admin/`)**
   - Filter complaints by status (`All`, `Reported`, `Assigned`, `Cleaned`).
   - Add municipal collection teams and assign them to complaints (`Reported → Assigned`).
   - Upload an **"After" proof photo** when marking a complaint `Cleaned` (`Assigned → Cleaned`), recording `resolved_at`.

5. **Citizen Tracking (`/my-complaints` & `/complaints/<id>`)**
   - Citizens see all their submitted reports, step-by-step progress, assigned team, and side-by-side **Before / After** photos.

---

## Project Structure

```text
cleancity/
├── app.py                  # Flask app factory, error handlers, CLI seed command
├── models.py               # SQLAlchemy models: User, Team, Complaint
├── seed.py                 # Sample seed data & placeholder PNG generator
├── routes/
│   ├── __init__.py         # Blueprint registration
│   ├── helpers.py          # Upload validation, coordinate parsing, admin_required
│   ├── auth.py             # Register, login, logout routes
│   ├── complaints.py       # Map view, report form, My Complaints, detail, uploads
│   └── admin.py            # Admin dashboard, team assignment, mark cleaned
├── templates/              # Jinja2 HTML templates
├── static/
│   ├── css/style.css       # Responsive styling
│   └── js/map.js           # Leaflet map, GPS picker, and photo preview logic
├── uploads/                # Uploaded before/after photos
├── tests/
│   └── test_app.py         # Automated end-to-end tests
├── requirements.txt
└── README.md
```

---

## Setup & Running Locally

1. **Navigate to the project folder**
   ```bash
   cd cleancity
   ```

2. **Create and activate a virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   flask run
   ```
   Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.
   On first startup, CleanCity automatically creates `cleancity.db` and seeds sample users, collection teams, and complaints (with sample images in `uploads/`). You can also run `flask seed` manually.

---

## Sample Demo Accounts

| Role    | Email                   | Password     |
|---------|-------------------------|--------------|
| Admin   | `admin@cleancity.local` | `admin123`   |
| Citizen | `asha@cleancity.local`  | `citizen123` |
| Citizen | `ravi@cleancity.local`  | `citizen123` |

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## Screenshots

> Add screenshots of your local run here once captured:
> - **Live Map View**: `docs/screenshot-map.png`
> - **Report Form with Map Picker**: `docs/screenshot-report.png`
> - **Admin Dispatch Dashboard**: `docs/screenshot-admin.png`
> - **Before & After Proof Detail Page**: `docs/screenshot-detail.png`
