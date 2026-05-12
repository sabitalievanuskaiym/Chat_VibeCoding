"""
Final exam chat server: FastAPI + SQLite + static SPA (Tailwind).
Run: uvicorn main:app --reload --host 0.0.0.0 --port 8000
Docker: `docker build -t campus-chat .` && `docker run -p 8000:8000 campus-chat`

API: /api/users, /api/auth, /api/messages (+ PATCH/DELETE), /api/presence, /api/ai
Static SPA (keep in sync): `static/index.html` + `static/js/app.js`
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import crud
from app.db_migrate import ensure_schema
from app.database import Base, SessionLocal, engine
from app.routers import ai_tools, auth, messages, presence, users
from app.security import hash_password

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    db = SessionLocal()
    try:
        bot_name = crud.get_ai_assistant_username()
        if not crud.get_user_by_username(db, bot_name):
            crud.create_user(db, bot_name, hash_password("system-bot-do-not-use"), avatar_b64=None)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Campus Chat",
    description=(
        "REST API for accounts, avatars (Base64), messaging with images, AI assistant, "
        "presence/typing, simulated translation, and quick replies."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.include_router(users.router)
app.include_router(auth.router)
app.include_router(messages.router)
app.include_router(presence.router)
app.include_router(ai_tools.router)

app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
