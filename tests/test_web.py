from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

import cloud
from main import app


class Web(TestCase):
    def setUp(self):
        self.client = TestClient(
            app, base_url="https://testserver", headers={"origin": "https://testserver"}
        )
        self.addCleanup(self.client.close)

    def test_public_paths_and_private_redirect(self):
        self.assertIn("Make every", self.client.get("/").text)
        self.assertIn("₹44,850", self.client.get("/demo").text)
        self.assertIn("Welcome back", self.client.get("/dashboard").text)
        self.assertEqual(self.client.get("/static/mark.svg").status_code, 200)

    def test_forged_post_rejected(self):
        self.assertEqual(
            self.client.post(
                "/logout", headers={"origin": "https://other.test"}
            ).status_code,
            403,
        )

    def test_demo_is_separate_and_escaped(self):
        with patch("cloud.request", side_effect=AssertionError) as api:
            r = self.client.post(
                "/demo",
                data=dict(
                    action="add",
                    title="<script>test</script>",
                    day="2025-02-01",
                    category="Housing",
                    kind="expense",
                    amount="88",
                    period="All time",
                ),
            )
            self.assertIn("&lt;script&gt;test", r.text)
            self.assertNotIn("<script>test", r.text)
            self.assertNotIn("&lt;script&gt;test", self.client.get("/demo").text)
            api.assert_not_called()

    def test_login_load_refresh_and_logout(self):
        user = dict(id=str(uuid4()), email="test@example.org")
        token = dict(
            user=user,
            access_token="first-token",
            refresh_token="rotate",
            expires_in=3600,
        )
        with patch(
            "cloud.request",
            side_effect=[
                token,
                user,
                [],
                cloud.Expired(),
                dict(token, access_token="new-token"),
                [],
                user,
                None,
            ],
        ) as api:
            r = self.client.post(
                "/account/login", data={"email": user["email"], "password": "example"}
            )
            self.assertIn("Sign out", r.text)
            self.assertNotIn("first-token", r.text)
            self.assertIn("no-store", r.headers["cache-control"])
            self.assertIn("HttpOnly", r.history[0].headers["set-cookie"])
            self.assertIn("Secure", r.history[0].headers["set-cookie"])
            self.assertEqual(api.call_args.args[2], "first-token")
            self.assertEqual(self.client.get("/dashboard").status_code, 200)
            self.assertEqual(api.call_args.args[2], "new-token")
            self.client.post("/logout")
            self.assertFalse(self.client.cookies)
            self.assertIn("Welcome back", self.client.get("/dashboard").text)
