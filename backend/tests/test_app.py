import base64
import io
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import jwt
import mysql.connector
import requests
from werkzeug.security import generate_password_hash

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
        backend_app.limiter.reset()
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
        backend_app.limiter.reset()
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


class TestStep4AuthValidation(unittest.TestCase):
    def setUp(self):
        backend_app.limiter.reset()
        backend_app.app.testing = False
        backend_app.app.config["PROPAGATE_EXCEPTIONS"] = False
        self.client = backend_app.app.test_client()

    def test_signup_rejects_name_over_50_chars(self):
        resp = self.client.post("/api/signup", json={
            "name": "a" * 51,
            "email": "alice@example.com",
            "password": "password123",
            "confirm_password": "password123",
        })
        self.assertEqual(resp.status_code, 400)
        self.assertIn("50", resp.get_json()["error"])

    def test_signup_rejects_invalid_email(self):
        resp = self.client.post("/api/signup", json={
            "name": "alice",
            "email": "not-an-email",
            "password": "password123",
            "confirm_password": "password123",
        })
        self.assertEqual(resp.status_code, 400)
        self.assertIn("email", resp.get_json()["error"].lower())

    def test_signup_rejects_whitespace_only_password(self):
        resp = self.client.post("/api/signup", json={
            "name": "alice",
            "email": "alice@example.com",
            "password": "        ",
            "confirm_password": "        ",
        })
        self.assertEqual(resp.status_code, 400)

    def test_signup_rejects_password_over_128_chars(self):
        long_pw = "p" * 129
        resp = self.client.post("/api/signup", json={
            "name": "alice",
            "email": "alice@example.com",
            "password": long_pw,
            "confirm_password": long_pw,
        })
        self.assertEqual(resp.status_code, 400)
        self.assertIn("128", resp.get_json()["error"])

    def test_signup_normalizes_email_and_creates_account(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch.object(backend_app, "get_connection", return_value=mock_conn):
            resp = self.client.post("/api/signup", json={
                "name": "alice",
                "email": "Alice@Example.COM",
                "password": "password123",
                "confirm_password": "password123",
            })

        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.get_json(), {"message": "Account created"})
        executed_params = mock_cursor.execute.call_args[0][1]
        self.assertEqual(executed_params[0], "alice")
        self.assertEqual(executed_params[1], "alice@example.com")
        mock_conn.commit.assert_called_once()

    def test_signup_duplicate_returns_409(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.execute.side_effect = mysql.connector.IntegrityError("Duplicate entry")
        mock_conn.cursor.return_value = mock_cursor

        with patch.object(backend_app, "get_connection", return_value=mock_conn):
            resp = self.client.post("/api/signup", json={
                "name": "alice",
                "email": "alice@example.com",
                "password": "password123",
                "confirm_password": "password123",
            })

        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.get_json(), {"error": "Name or email already exists"})

    def test_signin_rejects_oversized_password_without_hitting_db(self):
        with patch.object(backend_app, "get_connection") as mock_get_conn, \
             patch.object(backend_app, "write_log") as mock_log:
            resp = self.client.post("/api/signin", json={
                "name": "alice",
                "password": "p" * 129,
            })

        self.assertEqual(resp.status_code, 401)
        mock_get_conn.assert_not_called()
        mock_log.assert_called_once_with(None, "login_failed", 401)

    def test_signin_succeeds_with_valid_credentials(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {
            "id": 7,
            "name": "alice",
            "password_hash": generate_password_hash("password123"),
        }
        mock_conn.cursor.return_value = mock_cursor

        with patch.object(backend_app, "get_connection", return_value=mock_conn), \
             patch.object(backend_app, "write_log") as mock_log:
            resp = self.client.post("/api/signin", json={
                "name": "alice",
                "password": "password123",
            })

        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertEqual(body["message"], "Signed in")
        decoded = jwt.decode(body["token"], backend_app.JWT_SECRET, algorithms=["HS256"])
        self.assertEqual(decoded["sub"], "7")
        mock_log.assert_called_once_with(7, "login", 200)


class TestStep5ConnectionPooling(unittest.TestCase):
    def tearDown(self):
        backend_app._db_pool = None

    def test_get_connection_initializes_pool_once_and_reuses_it(self):
        backend_app._db_pool = None
        mock_pool = MagicMock()
        mock_conn_1 = MagicMock()
        mock_conn_2 = MagicMock()
        mock_pool.get_connection.side_effect = [mock_conn_1, mock_conn_2]

        with patch.object(backend_app.pooling, "MySQLConnectionPool", return_value=mock_pool) as mock_pool_cls:
            conn_1 = backend_app.get_connection()
            conn_2 = backend_app.get_connection()

        mock_pool_cls.assert_called_once_with(
            pool_name="ai_chatbot_pool",
            pool_size=5,
            pool_reset_session=True,
            **backend_app.ai_chatbot_db_config,
        )
        self.assertIs(conn_1, mock_conn_1)
        self.assertIs(conn_2, mock_conn_2)
        self.assertEqual(mock_pool.get_connection.call_count, 2)


class TestStep6ChatAndOpenRouter(unittest.TestCase):
    def setUp(self):
        backend_app.limiter.reset()
        backend_app.app.testing = False
        backend_app.app.config["PROPAGATE_EXCEPTIONS"] = False
        self.client = backend_app.app.test_client()
        self.token = jwt.encode(
            {"sub": "5", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            backend_app.JWT_SECRET,
            algorithm="HS256",
        )
        self.auth_headers = {"Authorization": f"Bearer {self.token}"}

    def test_chat_closes_read_connection_before_calling_openrouter(self):
        events = []

        read_conn = MagicMock()
        read_cursor = MagicMock()
        read_cursor.fetchall.return_value = [
            {"role": "assistant", "content": "Hi there"},
            {"role": "user", "content": "Hello"},
        ]
        read_conn.cursor.return_value = read_cursor
        read_conn.close.side_effect = lambda: events.append("read_conn_closed")

        write_conn = MagicMock()
        write_cursor = MagicMock()
        write_conn.cursor.return_value = write_cursor
        write_conn.commit.side_effect = lambda: events.append("write_committed")

        mock_resp = MagicMock()
        mock_resp.json.return_value = {"choices": [{"message": {"content": "I am Sage!"}}]}

        def fake_post(*args, **kwargs):
            events.append("openrouter_called")
            sent_messages = kwargs["json"]["messages"]
            self.assertEqual(sent_messages[0]["role"], "system")
            # Newest-first DB rows were reversed back into chronological order
            self.assertEqual(sent_messages[1], {"role": "user", "content": "Hello"})
            self.assertEqual(sent_messages[2], {"role": "assistant", "content": "Hi there"})
            self.assertEqual(sent_messages[3], {"role": "user", "content": "Who are you?"})
            return mock_resp

        with patch.object(backend_app, "user_exists", return_value=True), \
             patch.object(backend_app, "get_connection", side_effect=[read_conn, write_conn]), \
             patch.object(backend_app.requests, "post", side_effect=fake_post), \
             patch.object(backend_app, "write_log") as mock_log:
            resp = self.client.post(
                "/api/chat",
                headers=self.auth_headers,
                json={"message": "Who are you?"},
            )

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {"reply": "I am Sage!"})
        self.assertEqual(events, ["read_conn_closed", "openrouter_called", "write_committed"])
        write_cursor.executemany.assert_called_once()
        mock_log.assert_called_once_with(5, "chat", 200)

    def test_chat_returns_502_when_openrouter_returns_none_content(self):
        read_conn = MagicMock()
        read_cursor = MagicMock()
        read_cursor.fetchall.return_value = []
        read_conn.cursor.return_value = read_cursor

        mock_resp = MagicMock()
        mock_resp.json.return_value = {"choices": [{"message": {"content": None}}]}

        with patch.object(backend_app, "user_exists", return_value=True), \
             patch.object(backend_app, "get_connection", return_value=read_conn) as mock_get_conn, \
             patch.object(backend_app.requests, "post", return_value=mock_resp), \
             patch.object(backend_app, "write_log") as mock_log, \
             self.assertLogs(backend_app.app.logger, level="ERROR"):
            resp = self.client.post(
                "/api/chat",
                headers=self.auth_headers,
                json={"message": "Hello"},
            )

        self.assertEqual(resp.status_code, 502)
        self.assertEqual(resp.get_json(), {"error": "AI service unavailable"})
        # Only 1 DB connection (read) — never attempted to insert None into chat_history
        self.assertEqual(mock_get_conn.call_count, 1)
        mock_log.assert_called_once_with(5, "chat", 502)

    def test_call_openrouter_handles_type_error_and_request_exception(self):
        bad_resp = MagicMock()
        bad_resp.json.return_value = {"choices": None}

        with patch.object(backend_app.requests, "post", return_value=bad_resp), \
             self.assertLogs(backend_app.app.logger, level="ERROR"):
            self.assertIsNone(backend_app.call_openrouter("test-model", []))

        with patch.object(backend_app.requests, "post", side_effect=requests.Timeout("timed out")), \
             self.assertLogs(backend_app.app.logger, level="ERROR"):
            self.assertIsNone(backend_app.call_openrouter("test-model", []))


class TestStep7RateLimiting(unittest.TestCase):
    def setUp(self):
        backend_app.limiter.reset()
        backend_app.app.testing = False
        backend_app.app.config["PROPAGATE_EXCEPTIONS"] = False
        self.client = backend_app.app.test_client()

    def test_signin_exceeding_rate_limit_returns_429_json(self):
        for _ in range(10):
            resp = self.client.post("/api/signin", json={})
            self.assertEqual(resp.status_code, 400)

        blocked = self.client.post("/api/signin", json={})
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(
            blocked.get_json(),
            {"error": "Too many requests, please try again later"},
        )


class TestStep8HistoryAndSignout(unittest.TestCase):
    def setUp(self):
        backend_app.limiter.reset()
        backend_app.app.testing = False
        backend_app.app.config["PROPAGATE_EXCEPTIONS"] = False
        self.client = backend_app.app.test_client()
        self.token = jwt.encode(
            {"sub": "9", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            backend_app.JWT_SECRET,
            algorithm="HS256",
        )
        self.auth_headers = {"Authorization": f"Bearer {self.token}"}

    def test_history_returns_messages_with_iso_timestamps(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        ts1 = datetime(2026, 12, 4, 1, 0, 0)
        ts2 = datetime(2026, 12, 4, 1, 0, 5)
        mock_cursor.fetchall.return_value = [
            {"id": 1, "role": "user", "content": "Hi", "created_at": ts1},
            {"id": 2, "role": "assistant", "content": "Hello!", "created_at": ts2},
        ]
        mock_conn.cursor.return_value = mock_cursor

        with patch.object(backend_app, "user_exists", return_value=True), \
             patch.object(backend_app, "get_connection", return_value=mock_conn):
            resp = self.client.get("/api/history", headers=self.auth_headers)

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {
            "messages": [
                {"id": 1, "role": "user", "content": "Hi", "created_at": ts1.isoformat()},
                {"id": 2, "role": "assistant", "content": "Hello!", "created_at": ts2.isoformat()},
            ]
        })
        mock_cursor.close.assert_called_once()
        mock_conn.close.assert_called_once()

    def test_signout_logs_logout_and_returns_200(self):
        with patch.object(backend_app, "user_exists", return_value=True), \
             patch.object(backend_app, "write_log") as mock_log:
            resp = self.client.post("/api/signout", headers=self.auth_headers)

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {"message": "Signed out"})
        mock_log.assert_called_once_with(9, "logout", 200)


class TestPhase2VisionUpload(unittest.TestCase):
    VALID_PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDRfake-png-data"

    def setUp(self):
        backend_app.limiter.reset()
        backend_app.app.testing = False
        backend_app.app.config["PROPAGATE_EXCEPTIONS"] = False
        self.client = backend_app.app.test_client()
        self.token = jwt.encode(
            {"sub": "11", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            backend_app.JWT_SECRET,
            algorithm="HS256",
        )
        self.auth_headers = {"Authorization": f"Bearer {self.token}"}

    def test_vision_requires_auth(self):
        resp = self.client.post("/api/vision")
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.get_json(), {"error": "Authentication required"})

    def test_vision_missing_image_returns_400(self):
        with patch.object(backend_app, "user_exists", return_value=True):
            resp = self.client.post(
                "/api/vision",
                headers=self.auth_headers,
                data={"question": "What is this?"},
                content_type="multipart/form-data",
            )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.get_json(), {"error": "An image file is required"})

    def test_vision_empty_file_returns_400(self):
        with patch.object(backend_app, "user_exists", return_value=True):
            resp = self.client.post(
                "/api/vision",
                headers=self.auth_headers,
                data={"image": (io.BytesIO(b""), "empty.png")},
                content_type="multipart/form-data",
            )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.get_json(), {"error": "Uploaded image file is empty"})

    def test_vision_rejects_spoofed_non_image_file(self):
        with patch.object(backend_app, "user_exists", return_value=True):
            resp = self.client.post(
                "/api/vision",
                headers=self.auth_headers,
                data={"image": (io.BytesIO(b"hello this is plain text"), "fake.png")},
                content_type="multipart/form-data",
            )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("Unsupported image format", resp.get_json()["error"])

    def test_vision_rejects_oversized_question(self):
        with patch.object(backend_app, "user_exists", return_value=True):
            resp = self.client.post(
                "/api/vision",
                headers=self.auth_headers,
                data={
                    "image": (io.BytesIO(self.VALID_PNG_BYTES), "photo.png"),
                    "question": "q" * 2001,
                },
                content_type="multipart/form-data",
            )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.get_json(), {"error": "Question is too long"})

    def test_vision_rejects_file_over_5mb_with_413_json(self):
        oversized = self.VALID_PNG_BYTES + (b"0" * (backend_app.MAX_IMAGE_BYTES + 100))
        with patch.object(backend_app, "user_exists", return_value=True):
            resp = self.client.post(
                "/api/vision",
                headers=self.auth_headers,
                data={"image": (io.BytesIO(oversized), "huge.png")},
                content_type="multipart/form-data",
            )
        self.assertEqual(resp.status_code, 413)
        self.assertEqual(resp.get_json(), {"error": "Image file is too large (max 5 MB)"})

    def test_vision_valid_png_upload_encodes_data_uri_and_saves_history(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        expected_data_uri = (
            "data:image/png;base64,"
            + base64.b64encode(self.VALID_PNG_BYTES).decode("ascii")
        )

        with patch.object(backend_app, "user_exists", return_value=True), \
             patch.object(backend_app, "call_openrouter", return_value="A green leaf.") as mock_or, \
             patch.object(backend_app, "get_connection", return_value=mock_conn), \
             patch.object(backend_app, "write_log") as mock_log:
            resp = self.client.post(
                "/api/vision",
                headers=self.auth_headers,
                data={
                    "image": (io.BytesIO(self.VALID_PNG_BYTES), "../my photo.png"),
                    "question": "What plant is this?",
                },
                content_type="multipart/form-data",
            )

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {"reply": "A green leaf."})

        # Confirm base64 data URI was sent to OpenRouter
        sent_messages = mock_or.call_args[0][1]
        self.assertEqual(sent_messages[1]["content"][0], {"type": "text", "text": "What plant is this?"})
        self.assertEqual(sent_messages[1]["content"][1], {
            "type": "image_url",
            "image_url": {"url": expected_data_uri},
        })

        # Confirm safe filename (no path traversal, no raw base64) was saved to chat_history
        inserted_rows = mock_cursor.executemany.call_args[0][1]
        self.assertEqual(inserted_rows, [
            (11, "user", "[Image: my_photo.png]\nWhat plant is this?"),
            (11, "assistant", "A green leaf."),
        ])
        mock_conn.commit.assert_called_once()
        mock_log.assert_called_once_with(11, "vision", 200)

    def test_vision_openrouter_failure_returns_502_without_saving_history(self):
        with patch.object(backend_app, "user_exists", return_value=True), \
             patch.object(backend_app, "call_openrouter", return_value=None), \
             patch.object(backend_app, "get_connection") as mock_get_conn, \
             patch.object(backend_app, "write_log") as mock_log:
            resp = self.client.post(
                "/api/vision",
                headers=self.auth_headers,
                data={"image": (io.BytesIO(self.VALID_PNG_BYTES), "photo.png")},
                content_type="multipart/form-data",
            )

        self.assertEqual(resp.status_code, 502)
        self.assertEqual(resp.get_json(), {"error": "AI service unavailable"})
        mock_get_conn.assert_not_called()
        mock_log.assert_called_once_with(11, "vision", 502)


if __name__ == "__main__":
    unittest.main()
