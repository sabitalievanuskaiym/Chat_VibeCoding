# Campus Chat

A small full-stack chat application built for a final exam / portfolio piece: **FastAPI** serves a JSON API plus a **single-page UI** (HTML, vanilla JavaScript, Tailwind CSS) from the `static/` folder. **SQLite** persists users and messages through **SQLAlchemy 2.0**.

---

## Live demo & video

| Item            | Link                                      |
| --------------- | ----------------------------------------- |
| **Live app**    | `https://chat-vibecoding.onrender.com/` (e.g. Render/Railway) |
| **Demo video**  | `https://youtu.be/UmbPWvlBTqY`                    |

Replace the placeholders after you deploy and upload your walkthrough.

---

## Features

### Core

- **User accounts**: register with username/password, optional **avatar (Base64 / data URL stored in SQLite)**, log in, log out (`localStorage` + `X-User-Id`).
- **User discovery**: list everyone (includes **`online`** from `last_seen_at`), optional `search`, `/api/users/search`.
- **Messaging**: text and/or **Base64 images**, full history, server-side `q` search, **PATCH** edit (own), **DELETE** soft-remove (own).
- **Inbox preview**: `GET /api/messages/inbox`.

### Presence & typing

- **Heartbeat** updates `last_seen_at` → **green/gray dots** in the roster.
- **Typing** (in-memory per process) drives **“User is typing…”** while the peer composes.

### AI extras (no API keys)

- **AI Assistant** seeded user with **keyword-heavy expert-style** replies (`fastapi`, `docker`, `code`, `help`, …).
- **Simulated translation** `POST /api/ai/translate` (`en` | `ru`).
- **Quick replies** `POST /api/ai/quick-replies` → three chips above the input.

### UI (keep in sync with `main.py`)

- Responsive sidebar/chat + mobile drawer, **dark mode**, timestamps, **emoji grid**, **paperclip** uploads, **Translate** buttons per message, **edit/delete** on own bubbles, quick-reply chips, typing line, default **canvas avatars** when no photo.

### DevOps

- **`Dockerfile`** for container runs.
- **`pytest`** covers auth, chat, images, edit/delete, translate, quick replies, presence.

---

## Tech stack

| Layer      | Choice                                      |
| ---------- | ------------------------------------------- |
| API        | FastAPI, Pydantic v2                        |
| ORM / DB   | SQLAlchemy 2.x, SQLite (`chat.db` by default) |
| Auth storage | Passlib `pbkdf2_sha256` hashes (portable across Python versions) |
| Server     | Uvicorn                                     |
| Frontend   | HTML + JS + Tailwind CDN                    |
| Tests      | Pytest + Starlette `TestClient` (needs `httpx`) |

---

## Project layout

```
chat-app/
├── main.py              # Routers + lifespan + static mount (paired with static/index.html)
├── Dockerfile
├── requirements.txt
├── pytest.ini
├── README.md
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── db_migrate.py    # SQLite ALTER helpers for older DB files
│   ├── models.py        # User (avatar, last_seen), Message (image, edited, deleted)
│   ├── schemas.py
│   ├── crud.py
│   ├── security.py
│   ├── ai_service.py    # Assistant + translate + quick replies
│   ├── presence_store.py
│   ├── user_view.py     # UserPublic + online flag
│   ├── deps.py
│   └── routers/
│       ├── users.py
│       ├── auth.py
│       ├── messages.py
│       ├── presence.py
│       └── ai_tools.py
├── static/
│   ├── index.html
│   └── js/
│       └── app.js
└── tests/
    ├── conftest.py
    └── test_api.py
```

`main.py` registers API routers **before** mounting `StaticFiles`, so `/api/...` and `/docs` keep working while `/` serves the SPA.

---

## How to run locally

### 1. Prerequisites

- Python **3.11+** recommended (3.13 works with this repo).

### 2. Clone / open the project

```bash
cd chat-app
```

### 3. Virtual environment & dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Start the server

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Open **http://127.0.0.1:8000** in a browser. Interactive docs live at **http://127.0.0.1:8000/docs**.

### 5. Run tests

```bash
pytest
```

---

## Environment variables

| Variable        | Purpose |
| --------------- | ------- |
| `DATABASE_URL`  | SQLAlchemy URL. Defaults to `sqlite:///…/chat.db`. On hosted Postgres providers, paste the provider’s URL (you would swap `sqlite` dialect for `postgresql+psycopg` in a production fork). |
| `PORT`          | Used by many hosts (Render, Railway). Start command example below. |

**Local default**: a `chat.db` file is created next to `main.py` on first launch.

---

## Deploying (Render / Railway style)

1. Set the start command (Linux):

   ```bash
   uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}
   ```

2. Point the platform root directory at `chat-app` (or the folder containing `main.py`).

3. Ensure `requirements.txt` is installed via the platform’s build step.

4. For SQLite on ephemeral disks, data resets when the dyno restarts—acceptable for demos; use a managed database for production.

### Docker (local)

```bash
docker build -t campus-chat .
docker run --rm -p 8000:8000 campus-chat
```

Then open **http://127.0.0.1:8000**.

---

## API cheat sheet

| Method & path | Description |
| ------------- | ----------- |
| `POST /api/users/register` | `{ username, password, avatar_b64? }` → `{ user }` (includes `online`, `avatar_b64`) |
| `POST /api/auth/login` | `{ username, password }` → `{ user }` |
| `GET /api/users` | Optional `?search=` |
| `GET /api/users/search?q=` | Username search |
| `POST /api/messages` | Header `X-User-Id`, `{ recipient_id, body?, image_b64? }` |
| `PATCH /api/messages/{id}` | Header `X-User-Id`, `{ body }` (sender only) |
| `DELETE /api/messages/{id}` | Header `X-User-Id` (sender only, soft delete) |
| `GET /api/messages/conversation/{other_id}` | Header `X-User-Id`, optional `?q=` |
| `GET /api/messages/inbox` | Header `X-User-Id`, optional `?limit=` |
| `POST /api/presence/heartbeat` | Header `X-User-Id` (204) |
| `POST /api/presence/typing` | Header `X-User-Id`, `{ peer_id }` (204) |
| `GET /api/presence/typing-from/{peer_id}` | Header `X-User-Id` → `{ typing: bool }` |
| `POST /api/ai/translate` | `{ text, target: "en"|"ru" }` |
| `POST /api/ai/quick-replies` | `{ last_message }` → `{ suggestions: [..3] }` |

---

## Academic honesty note

This codebase is meant as a **template / reference** for coursework. If your institution requires original work, adapt the copy, architecture, and features—and cite any assistance you received.

---

## License

Educational use — adjust as needed for your course policies.
