"""What protects the API itself. No service is needed."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("GEMINI_API_KEY", "test-key")

from app.routes.ai_limit import ai_uses
from app.security import MAX_BODY_BYTES
from tests.signed_in import signed_in_client


class SecurityTest(unittest.TestCase):
    def setUp(self):
        self.api = signed_in_client()

    def test_every_answer_has_the_security_headers(self):
        for path in ("/", "/api/auth/session", "/api/unknown"):
            with self.subTest(path=path):
                headers = self.api.get(path).headers
                self.assertEqual(headers["x-frame-options"], "DENY")
                self.assertEqual(headers["x-content-type-options"], "nosniff")
                self.assertEqual(headers["cache-control"], "no-store")

    def test_the_description_of_the_api_is_not_public(self):
        for path in ("/docs", "/redoc", "/openapi.json"):
            with self.subTest(path=path):
                self.assertEqual(self.api.get(path).status_code, 404)

    def test_large_requests_are_refused_before_they_are_read(self):
        response = self.api.post("/api/auth/session", content=b"x" * (MAX_BODY_BYTES + 1))
        self.assertEqual(response.status_code, 413)
        response = self.api.post("/api/auth/session", content=iter([b"x"]))
        self.assertEqual(response.status_code, 411)

    def test_long_values_are_refused(self):
        route = {"origin": "SGSIN", "destination": "NLRTM", "speed_knots": 14}
        for path, body in [
            ("/api/analyze", {"event": "x" * 20_001}),
            ("/api/analyze", {"event": "  "}),
            ("/api/routes", {**route, "closed_passages": ["suez"] * 21}),
            ("/api/routes", {**route, "origin": "x" * 11}),
        ]:
            with self.subTest(path=path, body=str(body)[:60]):
                self.assertEqual(self.api.post(path, json=body).status_code, 422)
        self.assertEqual(self.api.get("/api/events/search", params={"q": "x" * 201}).status_code, 422)

    def test_the_ai_model_cannot_be_used_without_end(self):
        with patch("app.routes.signals.refresh_signals", return_value={}) as refresh:
            for _ in range(ai_uses.limit):
                self.assertEqual(self.api.post("/api/signals/refresh").status_code, 200)
            response = self.api.post("/api/signals/refresh")
        self.assertEqual(response.status_code, 429)
        self.assertIn("retry-after", response.headers)
        self.assertEqual(refresh.call_count, ai_uses.limit)
        self.assertEqual(self.api.get("/api/routes/options").status_code, 200)


if __name__ == "__main__":
    unittest.main()
