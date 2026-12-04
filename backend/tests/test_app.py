import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
import mysql.connector

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Provide fallback env vars so tests can import app even without a local .env file
DEFAULT_TEST_ENV = {
    "DB_HOST": "localhost",
    "DB_USER": "root",
    "DB_PASSWORD": "",
    "DB_NAME": "ai_chatbot",
    "OPENROUTER_API_KEY": "test-api-key",
    "OPENROUTER_MODEL": "test-model",
    "OPENROUTER_VISION_MODEL": "test-vision-model",
    "JWT_SECRET": "test-secret-key-with-at-least-32-chars",
}
for _key, _val in DEFAULT_TEST_ENV.items():
    os.environ.setdefault(_key, _val)

import app as backend_app  # noqa: E402


class TestStep1EnvAndConfig(unittest.TestCase):
    def setUp(self):
        self.client = backend_app.app.test_client()

    def test_validate_env_passes_when_all_required_vars_set(self):
        with patch.dict(os.environ, DEFAULT_TEST_ENV, clear=True):
            backend_app.validate_env()

    def test_validate_env_raises_when_required_var_missing(self):
        incomplete = dict(DEFAULT_TEST_ENV)
        incomplete.pop("JWT_SECRET")
        incomplete.pop("OPENROUTER_API_KEY")
        with patch.dict(os.environ, incomplete, clear=True):
            with self.assertRaises(RuntimeError) as ctx:
                backend_app.validate_env()
            self.assertIn("JWT_SECRET", str(ctx.exception))
            self.assertIn("OPENROUTER_API_KEY", str(ctx.exception))

    def test_cors_allows_configured_localhost_and_127_origins(self):
        for origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
            resp = self.client.get("/api/me", headers={"Origin": origin})
            self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), origin)

    def test_cors_blocks_unlisted_origin(self):
        resp = self.client.get("/api/me", headers={"Origin": "https://evil.example"})
        self.assertIsNone(resp.headers.get("Access-Control-Allow-Origin"))


class TestStep2ErrorHandlers(unittest.TestCase):
    def setUp(self):
        backend_app.app.testing = False
        backend_app.app.config["PROPAGATE_EXCEPTIONS"] = False
        self.client = backend_app.app.test_client()

    def test_404_returns_json(self):
        resp = self.client.get("/api/does-not-exist")
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(resp.get_json(), {"error": "Endpoint not found"})

    def test_405_returns_json(self):
        resp = self.client.get("/api/signin")
        self.assertEqual(resp.status_code, 405)
        self.assertEqual(resp.get_json(), {"error": "Method not allowed"})

    def test_db_error_returns_503_json(self):
        with patch.object(
            backend_app,
            "get_connection",
            side_effect=mysql.connector.Error("Can't connect to MySQL server"),
        ):
            with self.assertLogs(backend_app.app.logger, level="ERROR"):
                resp = self.client.post(
                    "/api/signin",
                    json={"name": "alice", "password": "password123"},
                )
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.get_json(), {"error": "Database service unavailable"})

    def test_unexpected_exception_returns_500_json(self):
        with patch.object(
            backend_app,
            "get_connection",
            side_effect=RuntimeError("boom"),
        ):
            with self.assertLogs(backend_app.app.logger, level="ERROR"):
                resp = self.client.post(
                    "/api/signin",
                    json={"name": "alice", "password": "password123"},
                )
        self.assertEqual(resp.status_code, 500)
        self.assertEqual(resp.get_json(), {"error": "Internal server error"})


class TestStep3AuthAndJWT(unittest.TestCase):
    def setUp(self):
        backend_app.app.testing = False
        backend_app.app.config["PROPAGATE_EXCEPTIONS"] = False
        self.client = backend_app.app.test_client()

    def _make_token(self, payload):
        return jwt.encode(payload, backend_app.JWT_SECRET, algorithm="HS256")

    def test_missing_token_returns_401(self):
        resp = self.client.get("/api/me")
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.get_json(), {"error": "Authentication required"})

    def test_blank_bearer_token_returns_401(self):
        resp = self.client.get("/api/me", headers={"Authorization": "Bearer   "})
        self.assertEqual(resp.status_code, 401)

    def test_expired_token_returns_401(self):
        token = self._make_token({
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=10),
        })
        resp = self.client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 401)

    def test_token_missing_sub_returns_401_not_500(self):
        token = self._make_token({
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        })
        resp = self.client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 401)

    def test_token_with_non_int_sub_returns_401_not_500(self):
        token = self._make_token({
            "sub": "not-a-number",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        })
        resp = self.client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 401)

    def test_deleted_user_token_returns_401(self):
        token = self._make_token({
            "sub": "999",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        })
        with patch.object(backend_app, "user_exists", return_value=False):
            resp = self.client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 401)

    def test_valid_token_for_existing_user_returns_200(self):
        token = self._make_token({
            "sub": "42",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        })
        with patch.object(backend_app, "user_exists", return_value=True):
            resp = self.client.get("/api/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {"user_id": 42})


if __name__ == "__main__":
    unittest.main()
