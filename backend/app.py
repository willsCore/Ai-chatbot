
import base64
from functools import wraps
import re
from flask import Flask, g, jsonify, request
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import requests
import os
from dotenv import load_dotenv #Helper module to access secret keys in program
import mysql.connector
from mysql.connector import pooling
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename
import jwt
from datetime import datetime, timedelta, timezone
from persona import BOT_PERSONA

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

REQUIRED_ENV_VARS = [
    "DB_HOST",
    "DB_USER",
    "DB_NAME",
    "OPENROUTER_API_KEY",
    "OPENROUTER_MODEL",
    "JWT_SECRET",
]


def validate_env():
    """Ensure all required environment variables are set before serving requests."""
    missing = [var for var in REQUIRED_ENV_VARS if not os.getenv(var)]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")


validate_env()

openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
JWT_SECRET = os.getenv("JWT_SECRET")
openrouter_model = os.getenv("OPENROUTER_MODEL")
openrouter_vision_model = os.getenv("OPENROUTER_VISION_MODEL")

# database configuration loaded from .env
ai_chatbot_db_config = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME"),
}

_db_pool = None


# connection helper
def get_connection():
    global _db_pool
    if _db_pool is None:
        _db_pool = pooling.MySQLConnectionPool(
            pool_name="ai_chatbot_pool",
            pool_size=5,
            pool_reset_session=True,
            **ai_chatbot_db_config,
        )
    return _db_pool.get_connection()


cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if origin.strip()
]

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_IMAGE_BYTES
CORS(app, origins=cors_origins)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["120 per minute"],
    storage_uri="memory://",
)


@app.errorhandler(413)
def handle_payload_too_large(_exc):
    return jsonify({"error": "Image file is too large (max 5 MB)"}), 413


@app.errorhandler(429)
def handle_rate_limit(_exc):
    return jsonify({"error": "Too many requests, please try again later"}), 429


@app.errorhandler(mysql.connector.Error)
def handle_db_error(exc):
    app.logger.error("Database error: %r", exc)
    return jsonify({"error": "Database service unavailable"}), 503


@app.errorhandler(404)
def handle_not_found(_exc):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(405)
def handle_method_not_allowed(_exc):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    if isinstance(exc, HTTPException):
        return jsonify({"error": exc.description}), exc.code
    app.logger.exception("Unhandled server error: %r", exc)
    return jsonify({"error": "Internal server error"}), 500


EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_NAME_LEN = 50
MAX_EMAIL_LEN = 255
MIN_PASSWORD_LEN = 8
MAX_PASSWORD_LEN = 128


def clean_text(data, field):
    """Return the field as a stripped string, or None if missing or not text."""
    value = data.get(field)
    if not isinstance(value, str):
        return None
    return value.strip()


def check_required(data, fields):
    """Return an error message for the first missing field, else None."""
    for field in fields:
        if not clean_text(data, field):
            return f"{field} is required"
    return None

def get_current_user_id():
    """Return the user id from the Bearer token, or None if missing or invalid."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[len("Bearer "):].strip()
    if not token:
        return None
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        return None


def user_exists(user_id):
    """Verify the authenticated user still exists in the database."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT 1 FROM users WHERE id = %s", (user_id,))
        return cursor.fetchone() is not None
    finally:
        cursor.close()
        conn.close()


def require_auth(fn):
    """Ensure the request carries a valid Bearer token for an existing user."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_id = get_current_user_id()
        if user_id is None or not user_exists(user_id):
            return jsonify({"error": "Authentication required"}), 401
        g.user_id = user_id
        return fn(*args, **kwargs)
    return wrapper

def write_log(user_id, event_type, status_code):
    """Record one event. Never raises, so a logging failure can't break a request."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO logs (user_id, event_type, path, method, status_code) VALUES (%s, %s, %s, %s, %s)",
                (user_id, event_type, request.path, request.method, status_code),
            )
            conn.commit()
        finally:
            cursor.close()
            conn.close()
    except mysql.connector.Error as exc:
        print("Audit log failed:", repr(exc))

@app.route("/api/me", methods=["GET"])
@require_auth
def me():
    return jsonify({"user_id": g.user_id}), 200


@app.route("/api/signup", methods=["POST"])
@limiter.limit("10 per hour")
def signup():
    """Create a new user account."""
    # silent=True returns None on bad JSON instead of crashing; "or {}" gives an empty dict
    data = request.get_json(silent=True) or {}

    # Cheap checks run first so invalid requests never touch the database
    error = check_required(data, ["name", "email"])
    if error:
        return jsonify({"error": error}), 400

    name = clean_text(data, "name")
    email = clean_text(data, "email").lower()
    password = data.get("password")
    confirm_password = data.get("confirm_password")

    if len(name) > MAX_NAME_LEN:
        return jsonify({"error": f"Name must be at most {MAX_NAME_LEN} characters"}), 400

    if len(email) > MAX_EMAIL_LEN or not EMAIL_REGEX.match(email):
        return jsonify({"error": "A valid email address is required"}), 400

    # isinstance guards against non-text input such as a number; also reject blank/oversized passwords
    if not isinstance(password, str) or not password.strip() or len(password) < MIN_PASSWORD_LEN:
        return jsonify({"error": f"Password must be at least {MIN_PASSWORD_LEN} characters"}), 400

    if len(password) > MAX_PASSWORD_LEN:
        return jsonify({"error": f"Password must be at most {MAX_PASSWORD_LEN} characters"}), 400

    # Confirm password is only a frontend check; it is never stored
    if password != confirm_password:
        return jsonify({"error": "Passwords do not match"}), 400

    # Store only the salted hash, never the plain password
    hashed = generate_password_hash(password)

    conn = get_connection()
    cursor = conn.cursor()
    try:
        # %s placeholders keep user input separate from the SQL (blocks SQL injection)
        cursor.execute(
            "INSERT INTO `users`(`name`, `email`, `password_hash`) VALUES (%s, %s, %s)",
            (name, email, hashed),
        )
        conn.commit()  # without commit, the insert is discarded
        return jsonify({"message": "Account created"}), 201
    except mysql.connector.IntegrityError:
        # UNIQUE rule on name or email was broken (MySQL error 1062)
        return jsonify({"error": "Name or email already exists"}), 409
    finally:
        # Runs on success and on failure, so connections never pile up
        cursor.close()
        conn.close()

@app.route("/api/signin", methods=['POST'])
@limiter.limit("10 per minute")
def signin():
    """Sign a user in with name and password."""
    data = request.get_json(silent=True) or {}

    name = clean_text(data, "name")
    password = data.get("password")

    if not name:
        return jsonify({"error": "name is required"}), 400
    if not isinstance(password, str) or not password:
        return jsonify({"error": "password is required"}), 400
    if len(name) > MAX_NAME_LEN or len(password) > MAX_PASSWORD_LEN:
        write_log(None, "login_failed", 401)
        return jsonify({"error": "Invalid name or password"}), 401

    
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name, password_hash FROM users WHERE name = %s",
            (name,),
        )
        row = cursor.fetchone()

        #Create on token on signin

        if row is None or not check_password_hash(row["password_hash"], password):
            write_log(None, "login_failed", 401)
            return jsonify({"error": "Invalid name or password"}), 401

        token = jwt.encode(
            {"sub": str(row["id"]), "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            JWT_SECRET,
            algorithm="HS256",
        )

        write_log(row["id"], "login", 200)
        return jsonify({"message": "Signed in", "token": token}), 200

    finally:
        cursor.close()
        conn.close()



def call_openrouter(model, messages, timeout=30):
    """Send a chat completion request to OpenRouter and return the text reply, or None on failure."""
    if not model:
        app.logger.error("OpenRouter model is not configured")
        return None
    try:
        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {openrouter_api_key}",
                "Content-Type": "application/json",
            },
            json={"model": model, "messages": messages},
            timeout=timeout,
        )
        resp.raise_for_status()
        payload = resp.json()
        reply = payload["choices"][0]["message"]["content"]
        if not isinstance(reply, str) or not reply.strip():
            app.logger.error("OpenRouter returned empty or non-text content: %r", payload)
            return None
        return reply
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as exc:
        app.logger.error("OpenRouter call failed: %r", exc)
        return None


@app.route("/api/chat", methods=['POST'])
@limiter.limit("20 per minute")
@require_auth
def chat():
    """Send a message to the AI bot and return its reply."""
    user_id = g.user_id

    data = request.get_json(silent=True) or {}
    message = clean_text(data, "message")
    if not message:
        return jsonify({"error": "Message is required"}), 400

    if len(message) > 2000:
        return jsonify({"error": "Message is too long"}), 400

    # 1. Fetch recent history, then immediately release the pooled DB connection
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT role, content FROM chat_history WHERE user_id = %s ORDER BY created_at DESC, id DESC LIMIT 10",
            (user_id,),
        )
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    rows.reverse()
    history_msgs = [{"role": r["role"], "content": r["content"]} for r in rows]
    messages = [{"role": "system", "content": BOT_PERSONA}] + history_msgs
    messages.append({"role": "user", "content": message})

    # 2. Call OpenRouter without holding a DB connection open
    reply = call_openrouter(openrouter_model, messages, timeout=30)
    if reply is None:
        write_log(user_id, "chat", 502)
        return jsonify({"error": "AI service unavailable"}), 502

    # 3. Persist both messages together using a fresh pooled connection
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.executemany(
            "INSERT INTO chat_history (user_id, role, content) VALUES (%s, %s, %s)",
            [
                (user_id, "user", message),
                (user_id, "assistant", reply),
            ],
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    write_log(user_id, "chat", 200)
    return jsonify({"reply": reply}), 200

@app.route("/api/history", methods=["GET"])
@require_auth
def history():
    """Return the signed-in user's messages, oldest first."""
    user_id = g.user_id

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, role, content, created_at FROM chat_history WHERE user_id = %s ORDER BY created_at ASC, id ASC",
            (user_id,),
        )
        rows = cursor.fetchall()
        for row in rows:
            row["created_at"] = row["created_at"].isoformat()
        return jsonify({"messages": rows}), 200
    finally:
        cursor.close()
        conn.close()




@app.route("/api/signout", methods=["POST"])
@require_auth
def signout():
    """Record that the signed-in user signed out."""
    user_id = g.user_id

    write_log(user_id, "logout", 200)
    return jsonify({"message": "Signed out"}), 200

def detect_image_mime(data):
    """Identify image MIME type from file magic bytes, or return None if unsupported."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@app.route("/api/vision", methods=["POST"])
@limiter.limit("10 per minute")
@require_auth
def vision():
    """Describe an uploaded image file, or answer a question about it."""
    user_id = g.user_id

    image_file = request.files.get("image")
    if image_file is None or not image_file.filename:
        return jsonify({"error": "An image file is required"}), 400

    question = (request.form.get("question") or "").strip() or "Describe this image in detail."
    if len(question) > 2000:
        return jsonify({"error": "Question is too long"}), 400

    image_bytes = image_file.read(MAX_IMAGE_BYTES + 1)
    if not image_bytes:
        return jsonify({"error": "Uploaded image file is empty"}), 400
    if len(image_bytes) > MAX_IMAGE_BYTES:
        return jsonify({"error": "Image file is too large (max 5 MB)"}), 413

    mime_type = detect_image_mime(image_bytes)
    if mime_type is None:
        return jsonify({"error": "Unsupported image format. Use PNG, JPEG, GIF, or WebP."}), 400

    encoded = base64.b64encode(image_bytes).decode("ascii")
    data_uri = f"data:{mime_type};base64,{encoded}"

    messages = [
        {"role": "system", "content": BOT_PERSONA},
        {"role": "user", "content": [
            {"type": "text", "text": question},
            {"type": "image_url", "image_url": {"url": data_uri}},
        ]},
    ]

    reply = call_openrouter(openrouter_vision_model, messages, timeout=60)
    if reply is None:
        write_log(user_id, "vision", 502)
        return jsonify({"error": "AI service unavailable"}), 502

    safe_name = secure_filename(image_file.filename) or "uploaded_image"

    # Save both messages so they appear on the history page (without storing raw base64)
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.executemany(
            "INSERT INTO chat_history (user_id, role, content) VALUES (%s, %s, %s)",
            [
                (user_id, "user", f"[Image: {safe_name}]\n{question}"),
                (user_id, "assistant", reply),
            ],
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    write_log(user_id, "vision", 200)
    return jsonify({"reply": reply}), 200


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_mode)
    



