"""Shared test helpers."""

from app.services.accounts import CONSENT_VERSION

PASSWORD = "Long-Enough-Password-1"


def register(client, email):
    resp = client.post("/api/v1/parents/register", json={
        "email": email, "password": PASSWORD, "consent_version": CONSENT_VERSION, "consent_accepted": True})
    assert resp.status_code == 201, resp.text
    login = client.post("/api/v1/parents/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def add_child(client, parent_headers, nickname="Asha Rao", age=6, limit=None):
    body = {"nickname": nickname, "age": age, "consent_version": CONSENT_VERSION, "consent_accepted": True}
    if limit is not None:
        body["daily_limit_minutes"] = limit
    resp = client.post("/api/v1/parents/children", headers=parent_headers, json=body)
    assert resp.status_code == 201, resp.text
    return resp.json()


def play_as(client, parent_headers, child_id):
    resp = client.post(f"/api/v1/parents/children/{child_id}/play-token", headers=parent_headers)
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def child_quests(client, headers):
    return {q["id"]: q for q in client.get("/api/v1/child/quests", headers=headers).json()}


def visit(client, headers, quest_id, location):
    return client.post(f"/api/v1/child/quests/{quest_id}/actions", headers=headers,
                       json={"type": "visit", "location": location})


def complete_welcome(client, headers):
    assert client.post("/api/v1/child/quests/welcome-to-city/accept", headers=headers).status_code == 201
    for place in ["library", "school", "park"]:
        assert visit(client, headers, "welcome-to-city", place).status_code == 200
