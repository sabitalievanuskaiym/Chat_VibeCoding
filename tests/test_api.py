"""API smoke tests — run with: pytest from project root."""

import uuid

import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def unique_username():
    return f"user_{uuid.uuid4().hex[:8]}"


def test_register_and_login(client, unique_username):
    r = client.post(
        "/api/users/register",
        json={"username": unique_username, "password": "secret123"},
    )
    assert r.status_code == 201
    uid = r.json()["user"]["id"]
    assert "online" in r.json()["user"]

    r2 = client.post(
        "/api/auth/login",
        json={"username": unique_username, "password": "secret123"},
    )
    assert r2.status_code == 200
    assert r2.json()["user"]["id"] == uid


def test_duplicate_register(client, unique_username):
    client.post("/api/users/register", json={"username": unique_username, "password": "secret123"})
    r = client.post("/api/users/register", json={"username": unique_username, "password": "otherpass"})
    assert r.status_code == 400


def test_list_users_contains_ai(client):
    r = client.get("/api/users")
    assert r.status_code == 200
    names = {u["username"] for u in r.json()}
    assert "AI Assistant" in names
    assert all("online" in u for u in r.json())


def test_search_users(client):
    r = client.get("/api/users/search", params={"q": "AI"})
    assert r.status_code == 200
    assert any(u["username"] == "AI Assistant" for u in r.json())


def test_conversation_requires_header(client):
    r = client.get("/api/messages/conversation/1")
    assert r.status_code == 401


def test_send_and_fetch_conversation(client, unique_username):
    reg = client.post(
        "/api/users/register",
        json={"username": unique_username, "password": "secret123"},
    )
    uid = reg.json()["user"]["id"]

    users = client.get("/api/users").json()
    ai = next(u for u in users if u["username"] == "AI Assistant")

    headers = {"X-User-Id": str(uid)}
    send = client.post(
        "/api/messages",
        json={"recipient_id": ai["id"], "body": "Hello bot!"},
        headers=headers,
    )
    assert send.status_code == 201

    conv = client.get(f"/api/messages/conversation/{ai['id']}", headers=headers)
    assert conv.status_code == 200
    bodies = [m["body"] for m in conv.json()]
    assert "Hello bot!" in bodies
    assert len(bodies) >= 2  # user message + AI reply


def test_message_search_in_conversation(client, unique_username):
    reg = client.post(
        "/api/users/register",
        json={"username": unique_username, "password": "secret123"},
    )
    uid = reg.json()["user"]["id"]
    users = client.get("/api/users").json()
    other = next(u for u in users if u["username"] == "AI Assistant")
    headers = {"X-User-Id": str(uid)}
    client.post(
        "/api/messages",
        json={"recipient_id": other["id"], "body": "unique-needle-xyz"},
        headers=headers,
    )
    r = client.get(
        f"/api/messages/conversation/{other['id']}",
        params={"q": "unique-needle"},
        headers=headers,
    )
    assert r.status_code == 200
    assert len(r.json()) >= 1
    assert all("unique-needle" in m["body"].lower() for m in r.json())


def test_translate_and_quick_replies(client):
    tr = client.post("/api/ai/translate", json={"text": "Привет мир", "target": "en"})
    assert tr.status_code == 200
    assert "[EN]" in tr.json()["translated"]

    tr2 = client.post("/api/ai/translate", json={"text": "Hello", "target": "ru"})
    assert tr2.status_code == 200
    assert "[RU" in tr2.json()["translated"]

    qr = client.post("/api/ai/quick-replies", json={"last_message": "We need tests"})
    assert qr.status_code == 200
    assert len(qr.json()["suggestions"]) == 3


def test_heartbeat_sets_online(client, unique_username):
    reg = client.post(
        "/api/users/register",
        json={"username": unique_username, "password": "secret123"},
    ).json()
    uid = reg["user"]["id"]
    h = {"X-User-Id": str(uid)}
    hb = client.post("/api/presence/heartbeat", headers=h)
    assert hb.status_code == 204
    users = client.get("/api/users").json()
    me = next(u for u in users if u["id"] == uid)
    assert me["online"] is True


def test_edit_delete_message(client, unique_username):
    reg = client.post(
        "/api/users/register",
        json={"username": unique_username, "password": "secret123"},
    ).json()
    uid = reg["user"]["id"]
    users = client.get("/api/users").json()
    ai = next(u for u in users if u["username"] == "AI Assistant")
    h = {"X-User-Id": str(uid)}
    mid = client.post(
        "/api/messages",
        json={"recipient_id": ai["id"], "body": "edit-me-please"},
        headers=h,
    ).json()["id"]

    patch = client.patch(f"/api/messages/{mid}", json={"body": "edited-body"}, headers=h)
    assert patch.status_code == 200
    assert patch.json()["body"] == "edited-body"
    assert patch.json()["edited_at"] is not None

    delr = client.delete(f"/api/messages/{mid}", headers=h)
    assert delr.status_code == 204

    conv = client.get(f"/api/messages/conversation/{ai['id']}", headers=h).json()
    assert mid not in {m["id"] for m in conv}


def test_send_image_only_message(client, unique_username):
    reg = client.post(
        "/api/users/register",
        json={"username": unique_username, "password": "secret123"},
    ).json()
    uid = reg["user"]["id"]
    users = client.get("/api/users").json()
    ai = next(u for u in users if u["username"] == "AI Assistant")
    h = {"X-User-Id": str(uid)}
    tiny_png_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+X2ZkAAAAASUVORK5CYII="
    send = client.post(
        "/api/messages",
        json={"recipient_id": ai["id"], "body": "", "image_b64": tiny_png_b64},
        headers=h,
    )
    assert send.status_code == 201
    assert send.json()["image_b64"] == tiny_png_b64
