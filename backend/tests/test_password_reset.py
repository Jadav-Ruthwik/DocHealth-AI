"""Password recovery tests: no outbound emails or real personal data."""
import os
import unittest
from unittest.mock import patch
from datetime import datetime

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.models import AppUser, PasswordResetToken
from app.auth import verify_password


class PasswordResetFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The existing test suite creates the isolated SQLite database first.
        os.environ["RESEND_API_KEY"] = "test-only-not-a-real-api-key"
        os.environ["RESET_FROM_EMAIL"] = "DocHealth AI <demo@example.test>"
        os.environ["APP_PUBLIC_URL"] = "https://dochealthai.vercel.app"
        from main import app
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        for key in ("RESEND_API_KEY", "RESET_FROM_EMAIL", "APP_PUBLIC_URL"):
            os.environ.pop(key, None)

    def test_reset_link_single_use_and_unknown_email(self):
        registered = self.client.post("/api/auth/register", json={
            "email": "reset-demo@example.test", "password": "original-password-123"
        })
        self.assertEqual(registered.status_code, 201, registered.text)

        with patch("app.password_reset._send_email") as send:
            unknown = self.client.post("/api/auth/forgot-password", json={"email": "missing@example.test"})
            requested = self.client.post("/api/auth/forgot-password", json={"email": "reset-demo@example.test"})

        self.assertEqual(unknown.status_code, 200, unknown.text)
        self.assertEqual(requested.status_code, 200, requested.text)
        self.assertEqual(unknown.json(), requested.json())
        send.assert_called_once()
        email, link = send.call_args.args
        self.assertEqual(email, "reset-demo@example.test")
        self.assertIn("#reset-password=", link)
        token = link.split("#reset-password=", 1)[1]

        changed = self.client.post("/api/auth/reset-password", json={
            "token": token, "new_password": "a-different-password-123"
        })
        self.assertEqual(changed.status_code, 200, changed.text)
        replay = self.client.post("/api/auth/reset-password", json={
            "token": token, "new_password": "replay-password-123"
        })
        self.assertEqual(replay.status_code, 400)

        wrong = self.client.post("/api/auth/login", json={
            "email": "reset-demo@example.test", "password": "original-password-123"
        })
        right = self.client.post("/api/auth/login", json={
            "email": "reset-demo@example.test", "password": "a-different-password-123"
        })
        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(right.status_code, 200)

    def test_email_not_configured_fails_clearly(self):
        with patch.dict(os.environ, {"RESEND_API_KEY": "", "RESET_FROM_EMAIL": ""}):
            response = self.client.post("/api/auth/forgot-password", json={"email": "someone@example.test"})
        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()
