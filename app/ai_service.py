"""Mock AI: expert keyword replies, quick suggestions, and fake translation."""

from __future__ import annotations

import hashlib
import random
import re


def build_ai_reply(user_text: str, has_image: bool = False) -> str:
    """Rule-based assistant with expert-style answers for coursework keywords."""
    raw = user_text.strip()
    text = raw.lower()

    if has_image and not raw:
        return "Nice image! I cannot truly see pixels in this demo, but I appreciate you sharing it."

    if not text and has_image:
        return "Thanks for the photo attachment. If you add a caption, I can riff on that text too."

    if not text:
        return "I'm here. Ask me about FastAPI, Docker, SQLAlchemy, or type 'help' for a feature tour."

    # Expert / course-relevant mapping (priority order)
    if "fastapi" in text:
        return (
            "FastAPI tip: keep routers small, depend on `Session` via `Depends(get_db)`, "
            "and return Pydantic models for clean OpenAPI. Use `lifespan` for startup tasks like seeding bots."
        )
    if "sqlalchemy" in text or "sqlite" in text:
        return (
            "SQLAlchemy 2 style: prefer `Mapped[...]` columns, `sessionmaker`, and explicit `commit()` after writes. "
            "For SQLite exams, store small blobs as Base64 in `Text` columns if you must skip object storage."
        )
    if "docker" in text or "container" in text:
        return (
            "Docker checklist: slim `python:3.12-slim` base, `pip install -r requirements.txt`, "
            "expose `$PORT`, and run `uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}`."
        )
    if "async" in text or "await" in text:
        return (
            "Async note: FastAPI endpoints can be `async def` while SQLAlchemy classic sessions are sync—"
            "Starlette runs sync routes in a threadpool, which is fine for coursework scale."
        )
    if "code" in text or "bug" in text or "debug" in text:
        return (
            "Debugging flow: reproduce → read traceback → isolate the failing layer (HTTP vs DB vs JS). "
            "Add structured logs and a failing test that locks the regression."
        )
    if "help" in text or "how" in text:
        return (
            "You can: search people, send text or Base64 images, edit/delete your bubbles, translate for fun, "
            "use quick replies, and ping presence for online/typing indicators. Dark mode is in the header."
        )
    if any(w in text for w in ("hello", "hi", "hey")):
        return random.choice(
            [
                "Hello! I'm the built-in assistant—try keywords like *fastapi*, *docker*, or *code*.",
                "Hi! Ask something technical and I'll answer in an instructor-style voice.",
            ]
        )
    if "exam" in text or "project" in text:
        return "Good luck on the project—ship small vertical slices (auth → chat → polish) and document how to run."
    if "bye" in text or "goodnight" in text:
        return "Catch you later—your thread stays in SQLite until you delete it."
    if "?" in user_text:
        return (
            "Good question. In production I'd call an LLM API; here I map keywords to curated answers "
            f"while echoing part of: “{user_text[:120]}”."
        )

    snippets = [
        f"I read: “{user_text[:200]}{'…' if len(user_text) > 200 else ''}”. Want a deeper take? Mention *fastapi* or *docker*.",
        "Got it. If you need architecture guidance, ask about layers, tests, or deployment.",
        "Noted. Try asking about *SQLAlchemy*, *typing indicators*, or *REST design*.",
    ]
    return random.choice(snippets)


def quick_replies_from_last(last_message: str) -> list[str]:
    """Three short, context-aware chips for the composer."""
    base = last_message.strip() or "there"
    seed = int(hashlib.sha256(base.encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed)
    pool = [
        f"Sounds good — tell me more about: {base[:40]}{'…' if len(base) > 40 else ''}",
        "Can you share a concrete example or error message?",
        "I'll test that locally on my side too.",
        "Let's break that into smaller steps.",
        "Agreed. Should we document this in the README?",
        "Interesting — how does that interact with FastAPI routes?",
        "👍 Noted. What should we tackle next?",
    ]
    rng.shuffle(pool)
    return pool[:3]


_CYRILLICISH = str.maketrans(
    {
        "a": "а",
        "e": "е",
        "o": "о",
        "p": "р",
        "c": "с",
        "x": "х",
        "y": "у",
        "A": "А",
        "E": "Е",
        "O": "О",
        "P": "Р",
        "C": "С",
        "X": "Х",
        "Y": "У",
    }
)


def simulate_translate(text: str, target: str) -> str:
    """
    Fake translator for demo purposes (no external API).
    - target=en: lightly normalize English.
    - target=ru: visual faux-Cyrillic + Russian-ish wrapper (still readable for grading).
    """
    trimmed = text.strip()
    if not trimmed:
        return ""

    if target == "en":
        cleaned = re.sub(r"\s+", " ", trimmed)
        return f"[EN] {cleaned}"

    # faux Russian vibe for UI demo
    faux = trimmed.translate(_CYRILLICISH)
    return f"[RU · simulated] {faux}"
