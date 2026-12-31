"""The database is replaced by dictionaries, so no service is needed."""
import os
import unittest
from datetime import timedelta
from unittest.mock import patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from fastapi.testclient import TestClient

from app.main import app
from app.models.auth import MAX_PASSWORD_LENGTH
from app.services import auth_service
from app.services.auth_service import (
    SESSION_LENGTH,
    AccountError,
    account_attempts,
    address_attempts,
    save_account,
)
from app.utils.clock import utc_now

PASSWORD = "correct horse battery"


class FakeUsers:
    def __init__(self):
        self.records = {}

    def save(self, user):
        self.records[user["_id"]] = user

    def get(self, username):
        return self.records.get(username)


class FakeSessions:
    def __init__(self):
        self.records = {}

    def add(self, session):
        self.records[session["_id"]] = session

    def get(self, key):
        return self.records.get(key)

    def remove(self, key):
        self.records.pop(key, None)

    def remove_of_user(self, username):
        self.records = {k: s for k, s in self.records.items() if s["username"] != username}

    def remove_expired(self, now):
        self.records = {k: s for k, s in self.records.items() if s["expires_at"] > now}


class AuthTest(unittest.TestCase):
    def setUp(self):
        self.users, self.sessions = FakeUsers(), FakeSessions()
        for patcher in (
            patch.object(auth_service, "UserRepository", self.users),
            patch.object(auth_service, "SessionRepository", self.sessions),
            # Other tests leave a signed in person behind.
            patch.dict(app.dependency_overrides, clear=True),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        account_attempts.reset()
        address_attempts.reset()
        save_account("Sena", "Sena, analyst", PASSWORD)
        self.api = TestClient(app)

    def sign_in(self, username="sena", password=PASSWORD):
        return self.api.post("/api/auth/session", json={"username": username, "password": password})

    def session_user(self):
        return self.api.get("/api/auth/session").json()["user"]

    def test_every_other_address_needs_a_session(self):
        paths = app.openapi()["paths"]
        checked = 0
        for path, methods in paths.items():
            if path in ("/", "/api/auth/session"):
                continue
            for method in methods:
                with self.subTest(method=method, path=path):
                    self.assertEqual(self.api.request(method, path, json={}).status_code, 401)
                checked += 1
        self.assertGreater(checked, 20)

    def test_sign_in_and_out(self):
        self.assertIsNone(self.session_user())
        response = self.sign_in(" SENA ")
        self.assertEqual(response.status_code, 200)
        user = {"username": "sena", "name": "Sena, analyst"}
        self.assertEqual(response.json(), {"user": user})
        self.assertEqual(self.session_user(), user)
        self.assertEqual(self.api.get("/api/routes/options").status_code, 200)

        token = self.api.cookies["crisispilot_session"]
        self.assertEqual(self.api.delete("/api/auth/session").status_code, 204)
        self.assertEqual(self.sessions.records, {})
        # Also a copy of the cookie is worthless now.
        self.api.cookies.set("crisispilot_session", token)
        self.assertEqual(self.api.get("/api/routes/options").status_code, 401)

    def test_the_cookie_is_out_of_reach_for_scripts_and_other_sites(self):
        cookie = self.sign_in().headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=strict", cookie)

    def test_neither_password_nor_token_is_stored(self):
        self.sign_in()
        stored = f"{self.users.records} {self.sessions.records}"
        self.assertNotIn(PASSWORD, stored)
        self.assertNotIn(self.api.cookies["crisispilot_session"], stored)

    def test_wrong_name_and_wrong_password_look_the_same(self):
        answers = [self.sign_in(password="wrong password"), self.sign_in(username="nobody")]
        self.assertEqual([answer.status_code for answer in answers], [401, 401])
        self.assertEqual(answers[0].json(), answers[1].json())
        self.assertIsNone(self.session_user())

    def test_guessing_is_slowed_down(self):
        for _ in range(account_attempts.limit):
            self.assertEqual(self.sign_in(password="wrong password").status_code, 401)
        self.assertEqual(self.sign_in().status_code, 429)
        # Somebody at another address is not locked out by it.
        elsewhere = TestClient(app, client=("192.0.2.7", 50000))
        credentials = {"username": "sena", "password": PASSWORD}
        self.assertEqual(elsewhere.post("/api/auth/session", json=credentials).status_code, 200)

        later = utc_now() + timedelta(minutes=2)
        with patch("app.services.rate_limiter.utc_now", return_value=later):
            self.assertEqual(self.sign_in().status_code, 200)

    def test_one_address_cannot_try_many_accounts(self):
        with patch.object(auth_service, "_matches", return_value=False):
            answers = [
                self.sign_in(username=f"user{number}").status_code
                for number in range(address_attempts.limit + 1)
            ]
        self.assertEqual(answers[-2:], [401, 429])

    def test_signing_in_often_is_no_guessing(self):
        for _ in range(account_attempts.limit + 1):
            self.assertEqual(self.sign_in().status_code, 200)

    def test_a_session_ends_by_itself(self):
        self.sign_in()
        later = utc_now() + SESSION_LENGTH + timedelta(seconds=1)
        with patch.object(auth_service, "utc_now", return_value=later):
            self.assertIsNone(self.session_user())

    def test_a_new_password_ends_the_sessions(self):
        self.sign_in()
        save_account("sena", "Sena, planner", "another long password")
        self.assertIsNone(self.session_user())
        self.assertEqual(self.sign_in().status_code, 401)
        self.assertEqual(self.sign_in(password="another long password").json()["user"]["name"], "Sena, planner")

    def test_the_longest_password_can_sign_in(self):
        save_account("sena", "Sena", "x" * MAX_PASSWORD_LENGTH)
        self.assertEqual(self.sign_in(password="x" * MAX_PASSWORD_LENGTH).status_code, 200)

    def test_unusable_accounts_are_refused(self):
        for username, name, password in [
            ("s", "Sena", PASSWORD), ("şevval", "Şevval", PASSWORD), ("ok", " ", PASSWORD), ("ok", "Name", "short"),
            ("ok", "Name", "x" * (MAX_PASSWORD_LENGTH + 1)),
        ]:
            with self.subTest(username=username, name=name), self.assertRaises(AccountError):
                save_account(username, name, password)
        self.assertEqual(list(self.users.records), ["sena"])


if __name__ == "__main__":
    unittest.main()
