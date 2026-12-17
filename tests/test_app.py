"""End-to-end tests for CleanCity core workflows and security rules."""

import io
import os
import tempfile
import unittest

from app import create_app
from models import Complaint, Team, User, db
from seed import seed_if_empty


class CleanCityTestCase(unittest.TestCase):
    """Test suite covering auth, complaint reporting, map API, and admin flow."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test.db")
        self.upload_dir = os.path.join(self.temp_dir.name, "uploads")

        self.app = create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": f"sqlite:///{self.db_path}",
                "UPLOAD_FOLDER": self.upload_dir,
                "WTF_CSRF_ENABLED": False,
            }
        )
        self.client = self.app.test_client()

        with self.app.app_context():
            seed_if_empty(self.upload_dir)

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        self.temp_dir.cleanup()

    def _login(self, email, password):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    def _fake_png(self, name="test.png"):
        # Minimal valid PNG header + body bytes for upload tests
        data = b"\x89PNG\r\n\x1a\n" + b"0" * 64
        return (io.BytesIO(data), name)

    def test_seed_data_and_map_api(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"City Cleanliness Tracker", resp.data)

        api_resp = self.client.get("/api/complaints")
        self.assertEqual(api_resp.status_code, 200)
        items = api_resp.get_json()
        self.assertEqual(len(items), 4)

        reported_only = self.client.get("/api/complaints?status=Reported").get_json()
        self.assertEqual(len(reported_only), 2)

    def test_register_and_submit_complaint_validation(self):
        # Register new citizen
        reg = self.client.post(
            "/register",
            data={
                "name": "Meera",
                "email": "meera@example.com",
                "password": "password123",
                "confirm_password": "password123",
            },
            follow_redirects=True,
        )
        self.assertEqual(reg.status_code, 200)
        self.assertIn(b"Welcome to CleanCity, Meera!", reg.data)

        # Reject invalid file extension
        bad_file = self.client.post(
            "/report",
            data={
                "title": "Garbage pile",
                "description": "Near main gate",
                "latitude": "12.9710",
                "longitude": "77.5950",
                "before_photo": (io.BytesIO(b"not an image"), "malware.exe"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(bad_file.status_code, 400)
        self.assertIn(b"Invalid file type", bad_file.data)

        # Submit valid complaint
        good = self.client.post(
            "/report",
            data={
                "title": "Plastic pile on 5th Main",
                "description": "Needs pickup before evening.",
                "latitude": "12.9800",
                "longitude": "77.6100",
                "before_photo": self._fake_png("street.png"),
            },
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        self.assertEqual(good.status_code, 200)
        self.assertIn(b"Plastic pile on 5th Main", good.data)

        # Check citizen "My Complaints" view
        mine = self.client.get("/my-complaints")
        self.assertEqual(mine.status_code, 200)
        self.assertIn(b"Plastic pile on 5th Main", mine.data)

    def test_admin_route_protection(self):
        # Unauthenticated redirects to login
        anon = self.client.get("/admin/")
        self.assertEqual(anon.status_code, 302)

        # Citizen gets 403 Forbidden
        self._login("asha@cleancity.local", "citizen123")
        citizen_resp = self.client.get("/admin/")
        self.assertEqual(citizen_resp.status_code, 403)

    def test_admin_assign_and_mark_cleaned_workflow(self):
        self._login("admin@cleancity.local", "admin123")

        with self.app.app_context():
            reported = Complaint.query.filter_by(status="Reported").first()
            team = Team.query.first()
            cid, tid = reported.id, team.id

        # Cannot mark Cleaned before assigning a team
        early_clean = self.client.post(
            f"/admin/complaints/{cid}/clean",
            data={"after_photo": self._fake_png("after.png")},
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        self.assertIn(b"assign a collection team", early_clean.data)

        # Assign team
        assign_resp = self.client.post(
            f"/admin/complaints/{cid}/assign",
            data={"team_id": tid},
            follow_redirects=True,
        )
        self.assertEqual(assign_resp.status_code, 200)
        self.assertIn(b"assigned to", assign_resp.data)

        # Mark cleaned without photo fails
        no_photo = self.client.post(
            f"/admin/complaints/{cid}/clean",
            data={},
            follow_redirects=True,
        )
        self.assertIn(b"After photo required", no_photo.data)

        # Mark cleaned with proof photo succeeds
        clean_resp = self.client.post(
            f"/admin/complaints/{cid}/clean",
            data={"after_photo": self._fake_png("cleaned_proof.png")},
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        self.assertEqual(clean_resp.status_code, 200)
        self.assertIn(b"marked as Cleaned", clean_resp.data)

        with self.app.app_context():
            updated = db.session.get(Complaint, cid)
            self.assertEqual(updated.status, "Cleaned")
            self.assertIsNotNone(updated.after_photo)
            self.assertIsNotNone(updated.resolved_at)


if __name__ == "__main__":
    unittest.main()
