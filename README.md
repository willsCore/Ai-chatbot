# Sage — Full-Stack Multimodal AI Chatbot

A full-stack AI chatbot web application featuring **Sage**, an AI assistant powered by the OpenRouter API. Users can create an account, sign in with JWT authentication, chat with rolling conversation memory, upload images directly from their device for vision analysis, dictate prompts by voice, and search their persisted chat history.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Nuxt 4, Vue 3, Nuxt UI 4, Tailwind CSS 4, TypeScript |
| **Backend** | Python 3, Flask, PyJWT, Flask-CORS, Flask-Limiter, Werkzeug |
| **Database** | MySQL (XAMPP / phpMyAdmin) with `MySQLConnectionPool` |
| **AI Provider** | OpenRouter Chat Completions API (text + vision models) |

---

## Key Features

- **Secure Authentication:** Sign up and sign in with salted Werkzeug password hashes, HS256 JWT tokens (1-hour expiry), user-existence verification on every protected call, and rate-limited auth routes.
- **Context-Aware AI Chat:** Multi-turn conversations with Sage (`backend/persona.py`) using the last 10 saved messages per user as rolling context.
- **Device Image Vision:** Upload PNG, JPEG, GIF, or WebP images up to 5 MB via file picker, drag-and-drop, or clipboard paste (`POST /api/vision`) with server-side magic-byte validation.
- **Voice Dictation:** Hands-free speech-to-text input in Chrome and Edge via the browser Web Speech API (`useVoiceInput`).
- **ChatGPT-Style Responsive Workspace:** Dark/light theme toggle, collapsible desktop sidebar / mobile slideover drawer, optimistic messages, thinking shimmer, and sanitized Markdown (`marked` + `DOMPurify`) with copy buttons.
- **Searchable History Archive & Audit Logs:** Dedicated `/history` page with search, `All` / `Text` / `Vision` filters, and `Oldest` / `Newest` sorting, backed by per-user `chat_history` and system-wide `logs` tables.

---

## Project Structure

```text
ai_chatbot/
├── .env.example                 # Template for backend environment variables
├── database/
│   └── schema.sql               # MySQL schema (users, chat_history, logs)
├── backend/
│   ├── app.py                   # Flask REST API, auth, pooling, rate limits, OpenRouter
│   ├── persona.py               # Sage system prompt definition
│   ├── requirements.txt         # Pinned Python dependencies
│   └── tests/
│       └── test_app.py          # 38-test Python unittest suite
└── frontend/
    ├── nuxt.config.ts           # Nuxt 4, Nuxt UI 4, dark mode default, runtimeConfig
    ├── package.json             # Frontend scripts and dependencies
    └── app/
        ├── app.vue              # Root shell, Google Fonts, SEO/Open Graph meta
        ├── app.config.ts        # Green/neutral Nuxt UI color config
        ├── assets/css/main.css  # Theme CSS variables, neural grid, Markdown styles
        ├── layouts/             # default.vue (public) & workspace.vue (full-height chat)
        ├── middleware/          # auth.ts & guest.ts route guards
        ├── composables/         # useAuth, useApi, useChat, useMarkdown, useVoiceInput
        ├── components/          # ChatSidebar, ChatMessageBubble, ChatComposer
        ├── types/               # Shared TypeScript API & chat types
        └── pages/               # index.vue, signin.vue, signup.vue, chat.vue, history.vue
```

---

## Quick Start (Run Locally)

### 1. Database Setup (XAMPP / MySQL)
1. Start **MySQL** in XAMPP.
2. Open **phpMyAdmin** → **SQL** tab and execute `database/schema.sql`.
3. Confirm the `ai_chatbot` database is created with `users`, `chat_history`, and `logs`.

### 2. Backend Setup (Flask API)
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1        # macOS / Linux: source venv/bin/activate
pip install -r requirements.txt
```
Copy `.env.example` to `backend/.env`, fill in your values (never commit `.env`), and start the API:
```powershell
python app.py
```
The backend runs at `http://127.0.0.1:5000`.

### 3. Frontend Setup (Nuxt 4)
```powershell
cd frontend
npm install
npm run dev
```
The frontend runs at `http://localhost:3000`.

### Environment Variables (`backend/.env`)

| Variable | Required | Purpose |
|---|---|---|
| `DB_HOST`, `DB_USER`, `DB_NAME` | Yes | MySQL connection (`localhost`, `root`, `ai_chatbot` for XAMPP) |
| `DB_PASSWORD` | No | MySQL password (empty by default on XAMPP) |
| `OPENROUTER_API_KEY` | Yes | Your OpenRouter API key |
| `OPENROUTER_MODEL` | Yes | OpenRouter model ID for `/api/chat` |
| `OPENROUTER_VISION_MODEL` | For vision | OpenRouter vision-capable model ID for `/api/vision` |
| `JWT_SECRET` | Yes | Long random secret (32+ chars) used to sign HS256 tokens |
| `CORS_ORIGINS` | No | Comma-separated allowed origins (default: `http://localhost:3000,http://127.0.0.1:3000`) |
| `FLASK_DEBUG` | No | Set to `true` for local debug mode (default: `false`) |

---

## Meet Sage

Sage's persona lives in `backend/persona.py` and is prepended as the `system` message on every chat and vision call:

- **Direct & adaptable:** Leads with the answer, matches the user's tone, and stays concise for simple prompts or detailed for complex ones.
- **Honest & safe:** Clearly states uncertainty instead of fabricating facts, never pretends to be human, and politely declines harmful requests.
- **Context scope:** Uses the signed-in user's last 10 saved messages as rolling context; no external web tools or cross-user visibility.

---

## Database Schema

Defined in `database/schema.sql`:

| Table | Purpose | Key Constraints |
|---|---|---|
| `users` | Registered accounts (`name`, `email`, `password_hash`, `created_at`) | `name` (`VARCHAR(50)`) and `email` (`VARCHAR(255)`) are `UNIQUE`; passwords stored only as salted hashes |
| `chat_history` | Per-user message log (`user_id`, `role`, `content`, `created_at`) | `role` is `ENUM('user','assistant')`; `ON DELETE CASCADE` removes orphan messages when a user is deleted |
| `logs` | Audit trail (`user_id`, `event_type`, `path`, `method`, `status_code`, `created_at`) | Nullable `user_id` with `ON DELETE SET NULL` so security logs survive account deletion and record failed sign-ins |

---

## Backend API Reference

Protected routes require `Authorization: Bearer <token>` (obtained from `POST /api/signin`, valid for 1 hour). All errors return JSON in the form `{"error": "message"}`.

### Endpoints

| Method | Path | Auth | Rate Limit | Purpose | Status Codes |
|---|---|---|---|---|---|
| `POST` | `/api/signup` | No | `10/hour` | Create an account (`name`, `email`, `password`, `confirm_password`) | `201`, `400`, `409`, `429` |
| `POST` | `/api/signin` | No | `10/min` | Authenticate with `name` + `password` and issue a 1h JWT | `200`, `400`, `401`, `429` |
| `POST` | `/api/signout` | Yes | `120/min` | Record a `logout` audit event (client discards stateless token) | `200`, `401` |
| `GET` | `/api/me` | Yes | `120/min` | Verify Bearer token and return `{"user_id": ...}` | `200`, `401` |
| `POST` | `/api/chat` | Yes | `20/min` | Send a text message (≤ 2000 chars) and receive Sage's reply | `200`, `400`, `401`, `429`, `502` |
| `POST` | `/api/vision` | Yes | `10/min` | Upload an image (`multipart/form-data`: `image` + optional `question`) | `200`, `400`, `401`, `413`, `429`, `502` |
| `GET` | `/api/history` | Yes | `120/min` | List the signed-in user's saved messages, oldest first | `200`, `401` |

### Status Codes

| Code | Meaning |
|---|---|
| `200` / `201` | Request succeeded / account created |
| `400` | Validation error (missing field, invalid email, unsupported image format, message too long) |
| `401` | Missing, expired, malformed, or deleted-user token, or invalid credentials |
| `409` | Username or email already exists |
| `413` | Uploaded image exceeds the 5 MB limit |
| `429` | Rate limit exceeded |
| `502` | OpenRouter request failed or returned an empty reply |
| `503` | MySQL database unavailable |

### Security & Reliability Highlights

- **Fail-fast startup validation:** Missing required env vars raise a `RuntimeError` immediately on boot.
- **Connection pooling & lifecycle:** Uses `MySQLConnectionPool(pool_size=5)`; `/api/chat` releases its read connection before awaiting OpenRouter and saves user + assistant rows together only after a valid reply.
- **Magic-byte image validation:** `/api/vision` inspects actual file header bytes (PNG, JPEG, GIF, WebP) instead of trusting extensions, sends a base64 Data URI to OpenRouter, and stores `[Image: <safe_filename>]` + question in `chat_history` so MySQL `TEXT` columns never overflow.
- **Consistent JSON errors:** Global Flask handlers return clean JSON for `404`, `405`, `413`, `429`, `mysql.connector.Error` (`503`), and unexpected exceptions (`500`).

---

## Frontend Architecture

### Pages

| Route | Layout & Guard | Description |
|---|---|---|
| `/` | `default` | Dark-first responsive hero with translucent floating navbar, theme toggle, and animated 3D neural core |
| `/signin`, `/signup` | `default` + `guest` | Responsive frosted glass auth forms with validation, show/hide password toggle, and Back to home link |
| `/chat` | `workspace` + `auth` | Full-height ChatGPT-style workspace with collapsible slideover sidebar, starter pills, optimistic messaging, unboxed Markdown replies, and floating multimodal composer (image upload + voice mic) |
| `/history` | `workspace` + `auth` | Searchable archive with `All` / `Text` / `Vision` filters, `Oldest` / `Newest` sorting, date dividers, and full Markdown rendering |

### Shared Composables (`frontend/app/composables/`)

- `useAuth` — Manages the `chatbot_token` cookie (`maxAge: 3600`, `sameSite: 'lax'`), `signUp`, `signIn`, `signOut`, and `extractApiError`.
- `useApi` — Wraps `$fetch` with automatic `Authorization` headers and centralized `401` session-expired redirects.
- `useChat` — Handles history loading, optimistic text/vision message sending, `URL.createObjectURL` preview cleanup, and error rollback.
- `useMarkdown` — Client-safe `marked` + `DOMPurify` HTML sanitization.
- `useVoiceInput` — Web Speech API wrapper with live recording state and `onUnmounted` cleanup.

---

## Testing & Verification

### Backend Unit Tests (38 tests)
Runs offline using Python's built-in `unittest` with mocked MySQL and OpenRouter calls:
```powershell
.\backend\venv\Scripts\python.exe -m unittest discover -s backend/tests -v
```

### Frontend Typecheck
```powershell
npm --prefix frontend run typecheck
```

---

## Project Status

- [x] **Task 1:** Database schema (`users`, `chat_history`, `logs`)
- [x] **Task 2:** Hardened Flask REST API, MySQL pooling, rate limiting, and 38 unit tests
- [x] **Task 3:** Responsive Nuxt 4 + Nuxt UI 4 frontend (`/`, `/signin`, `/signup`, `/chat`, `/history`)
- [x] **Task 4:** Multimodal voice input (Web Speech API) and device image upload vision (`POST /api/vision`)
