"""Account ownership tests use isolated synthetic data, never real medical records."""
import os
import tempfile
import unittest

import pymupdf
from fastapi.testclient import TestClient


class TestProtectedReports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.database_directory = tempfile.TemporaryDirectory()
        os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(cls.database_directory.name, "auth_test.db")
        os.environ["DOCHEALTH_SECRET_KEY"] = "ci-test-secret-only-do-not-use-in-production-1234567890"
        from main import app
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls.database_directory.cleanup()

    def test_owner_scoping_and_login(self):
        a = self.client.post("/api/auth/register", json={
            "email": "demo-a@example.test", "password": "synthetic-only-a-123"
        })
        b = self.client.post("/api/auth/register", json={
            "email": "demo-b@example.test", "password": "synthetic-only-b-123"
        })
        self.assertEqual(a.status_code, 201, a.text)
        self.assertEqual(b.status_code, 201, b.text)
        a_headers = {"Authorization": "Bearer " + a.json()["access_token"]}
        b_headers = {"Authorization": "Bearer " + b.json()["access_token"]}

        self.assertEqual(self.client.get("/api/reports").status_code, 401)
        self.assertEqual(self.client.get("/api/reports", headers=a_headers).json(), [])
        self.assertEqual(self.client.get("/api/auth/me", headers=b_headers).json()["email"], "demo-b@example.test")

        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((40, 80), "SYNTHETIC LABORATORY REPORT - NOT FOR CLINICAL USE")
        page.insert_text((40, 110), "Hemoglobin 13.8 g/dL 12.0 - 16.0")
        raw = document.tobytes()
        document.close()

        uploaded = self.client.post(
            "/api/reports/upload",
            headers=a_headers,
            files={"file": ("synthetic-cbc.pdf", raw, "application/pdf")},
        )
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        rid = uploaded.json()["id"]
        self.assertEqual(uploaded.json()["total_tests_extracted"], 1)

        self.assertEqual(len(self.client.get("/api/reports", headers=a_headers).json()), 1)
        self.assertEqual(self.client.get("/api/reports", headers=b_headers).json(), [])
        self.assertEqual(self.client.get(f"/api/reports/{rid}", headers=b_headers).status_code, 404)
        self.assertEqual(self.client.get(f"/api/reports/{rid}/download", headers=b_headers).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/reports/{rid}", headers=b_headers).status_code, 404)

        summary = self.client.post(
            f"/api/reports/{rid}/ask", json={"question": "summarize this report"},
            headers=a_headers,
        )
        self.assertEqual(summary.status_code, 200)
        self.assertIn("1 extracted", summary.json()["answer"])

        pdf = self.client.get(f"/api/reports/{rid}/download", headers=a_headers)
        self.assertEqual(pdf.status_code, 200, pdf.text)
        self.assertEqual(pdf.headers["content-type"], "application/pdf")

        deleted = self.client.delete(f"/api/reports/{rid}", headers=a_headers)
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/api/reports/{rid}", headers=a_headers).status_code, 404)

    def test_invalid_token_and_weak_password(self):
        r = self.client.get("/api/reports", headers={"Authorization": "Bearer corrupted.token"})
        self.assertEqual(r.status_code, 401)
        invalid = self.client.post("/api/auth/register", json={
            "email": "test@example.test", "password": "short"
        })
        self.assertEqual(invalid.status_code, 422)


if __name__ == "__main__":
    unittest.main()
