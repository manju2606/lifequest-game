"""API behaviour for parents, children, quests, progress, play time and privacy."""


from helpers import PASSWORD, add_child, child_quests, complete_welcome, play_as, register, visit
from app.services.accounts import CONSENT_VERSION


# ------------------------------------------------------------------ parents and consent
def test_health_reports_content_version(client):
    body = client.get("/api/v1/health").json()
    assert body["status"] == "ok" and body["content"] == "lifequest-core@1.0.0"


def test_parent_registration_requires_current_consent(client):
    base = {"email": "consent.check@example.test", "password": PASSWORD}
    no = client.post("/api/v1/parents/register", json={**base, "consent_version": CONSENT_VERSION, "consent_accepted": False})
    assert no.status_code == 422 and no.json()["error"]["code"] == "consent_required"
    old = client.post("/api/v1/parents/register", json={**base, "consent_version": "2020-01", "consent_accepted": True})
    assert old.json()["error"]["code"] == "consent_version_mismatch"
    short = client.post("/api/v1/parents/register", json={"email": "x@example.test", "password": "short",
                                                          "consent_version": CONSENT_VERSION, "consent_accepted": True})
    assert short.status_code == 422


def test_duplicate_email_and_wrong_password(client, parent_a):
    dup = client.post("/api/v1/parents/register", json={
        "email": "parent.a@example.test", "password": PASSWORD, "consent_version": CONSENT_VERSION,
        "consent_accepted": True})
    assert dup.status_code == 409
    bad = client.post("/api/v1/parents/login", json={"email": "parent.a@example.test", "password": "wrong-password-x"})
    assert bad.status_code == 401 and bad.json()["error"]["code"] == "invalid_credentials"


# ------------------------------------------------------------------ child profiles
def test_child_profile_rules(client, parent_a):
    base = {"consent_version": CONSENT_VERSION, "consent_accepted": True}

    def create(**overrides):
        return client.post("/api/v1/parents/children", headers=parent_a, json={**base, **overrides})

    assert create(nickname="Tiny Tim", age=4).status_code == 422
    assert create(nickname="Big Kid", age=16).status_code == 422
    assert create(nickname="Asha2", age=7).json()["error"]["code"] == "invalid_nickname"
    assert create(nickname="www fun kid", age=7).json()["error"]["code"] == "invalid_nickname"
    assert create(nickname="Asha Rao", age=7, daily_limit_minutes=5).status_code == 422
    assert create(nickname="Asha Rao", age=7, consent_accepted=False).json()["error"]["code"] == "consent_required"

    child = add_child(client, parent_a, nickname="Kiran Das", age=7)
    assert child["daily_limit_minutes"] == 30
    assert child["avatar"]["accessory"] == "backpack"  # default preset "explorer"


def test_parents_cannot_see_or_change_each_others_children(client, parent_a, parent_b):
    child = add_child(client, parent_a, nickname="Ravi Kumar", age=9)
    assert client.get(f"/api/v1/parents/children/{child['id']}/progress", headers=parent_b).status_code == 404
    assert client.patch(f"/api/v1/parents/children/{child['id']}", headers=parent_b,
                        json={"daily_limit_minutes": 60}).status_code == 404
    assert client.get(f"/api/v1/parents/children/{child['id']}/export", headers=parent_b).status_code == 404
    names_b = [c["nickname"] for c in client.get("/api/v1/parents/children", headers=parent_b).json()]
    assert "Ravi Kumar" not in names_b


def test_token_types_are_separate(client, parent_a):
    child = add_child(client, parent_a, nickname="Meera Shah", age=7)
    child_headers = play_as(client, parent_a, child["id"])
    assert client.get("/api/v1/parents/me", headers=child_headers).status_code == 401
    assert client.get("/api/v1/child/me", headers=parent_a).status_code == 401
    assert client.get("/api/v1/child/me", headers=child_headers).json()["nickname"] == "Meera Shah"


# ------------------------------------------------------------------ quests
def test_quests_are_filtered_by_age(client, parent_a):
    young = play_as(client, parent_a, add_child(client, parent_a, nickname="Little Anu", age=6)["id"])
    assert set(child_quests(client, young)) == {"welcome-to-city", "star-coin-hunt", "count-the-apples"}
    assert child_quests(client, young)["star-coin-hunt"]["status"] == "LOCKED"
    assert client.post("/api/v1/child/quests/star-coin-hunt/accept", headers=young).json()["error"]["code"] == "quest_locked"

    older = play_as(client, parent_a, add_child(client, parent_a, nickname="Dev Patel", age=13)["id"])
    assert set(child_quests(client, older)) == {"welcome-to-city", "city-helper", "number-mountain-summit"}
    assert client.post("/api/v1/child/quests/count-the-apples/accept", headers=older).status_code == 404


def test_visit_quest_completes_and_awards_once(client, parent_a):
    ch = play_as(client, parent_a, add_child(client, parent_a, nickname="Kiran Das", age=7)["id"])
    assert client.post("/api/v1/child/quests/welcome-to-city/hint", headers=ch).json()["error"]["code"] == "quest_not_active"
    accepted = client.post("/api/v1/child/quests/welcome-to-city/accept", headers=ch)
    assert accepted.status_code == 201 and "library" in accepted.json()["prompt"].lower()

    wrong = visit(client, ch, "welcome-to-city", "park").json()
    assert wrong["result"] == "not_yet" and not wrong["completed"]
    assert visit(client, ch, "welcome-to-city", "library").json()["result"] == "advanced"
    assert visit(client, ch, "welcome-to-city", "school").json()["result"] == "advanced"
    done = visit(client, ch, "welcome-to-city", "park").json()
    assert done["result"] == "quest_completed" and done["completed"]
    assert done["rewards"] == {"xp": 20, "stars": 1} and done["new_achievements"] == ["first-steps"]

    progress = client.get("/api/v1/child/progress", headers=ch).json()
    assert progress["adventure"] == {"xp": 20, "stars": 1}
    assert [a["name"] for a in progress["achievements"]] == ["First Steps"]
    assert child_quests(client, ch)["welcome-to-city"]["status"] == "COMPLETED"
    assert client.post("/api/v1/child/quests/welcome-to-city/accept", headers=ch).json()["error"]["code"] == "quest_already_started"
    assert visit(client, ch, "welcome-to-city", "park").json()["error"]["code"] == "quest_not_active"


def test_wrong_action_type_is_refused(client, parent_a):
    ch = play_as(client, parent_a, add_child(client, parent_a, nickname="Noor Ali", age=6)["id"])
    client.post("/api/v1/child/quests/count-the-apples/accept", headers=ch)
    bad_type = client.post("/api/v1/child/quests/count-the-apples/actions", headers=ch,
                           json={"type": "visit", "location": "park"})
    assert bad_type.json()["error"]["code"] == "action_not_valid"
    bad_choice = client.post("/api/v1/child/quests/count-the-apples/actions", headers=ch,
                             json={"type": "answer", "choice": 3})
    assert bad_choice.json()["error"]["code"] == "invalid_choice"


def test_active_quest_shows_current_step_without_answers(client, parent_a):
    ch = play_as(client, parent_a, add_child(client, parent_a, nickname="Ivy Cole", age=6)["id"])
    client.post("/api/v1/child/quests/count-the-apples/accept", headers=ch)
    current = child_quests(client, ch)["count-the-apples"]["current"]
    assert current["type"] == "answer" and current["question"]["options"] == ["4", "5", "6"]
    assert "correct" not in str(current) and "explain" not in str(current)
    assert child_quests(client, ch)["welcome-to-city"]["current"] is None


def test_visit_step_reports_its_target_location(client, parent_a):
    ch = play_as(client, parent_a, add_child(client, parent_a, nickname="Maya Ross", age=6)["id"])
    complete_welcome_partial = client.post("/api/v1/child/quests/welcome-to-city/accept", headers=ch)
    assert complete_welcome_partial.status_code == 201
    assert child_quests(client, ch)["welcome-to-city"]["current"]["target"] == "library"


def test_answer_quest_with_hints_wrong_answers_and_mastery(client, parent_a):
    ch = play_as(client, parent_a, add_child(client, parent_a, nickname="Noor Ali", age=6)["id"])
    client.post("/api/v1/child/quests/count-the-apples/accept", headers=ch)
    url = "/api/v1/child/quests/count-the-apples"

    first_hint = client.post(f"{url}/hint", headers=ch).json()["hint"]
    wrong = client.post(f"{url}/actions", headers=ch, json={"type": "answer", "choice": 0}).json()
    assert wrong["result"] == "incorrect" and wrong["message"].startswith("Try counting on from 3")
    assert client.post(f"{url}/hint", headers=ch).json()["hint"] != first_hint  # next curated hint

    assert client.post(f"{url}/actions", headers=ch, json={"type": "answer", "choice": 1}).json()["result"] == "advanced"
    client.post(f"{url}/actions", headers=ch, json={"type": "answer", "choice": 2})
    finished = client.post(f"{url}/actions", headers=ch, json={"type": "answer", "choice": 1}).json()
    assert finished["result"] == "quest_completed" and finished["rewards"] == {"xp": 30, "stars": 2}

    mastery = {m["skill"]: m for m in client.get("/api/v1/child/progress", headers=ch).json()["mastery"]}
    assert mastery["addition"] == {"skill": "addition", "correct": 1, "attempted": 2, "accuracy": 0.5}
    assert mastery["counting"] == {"skill": "counting", "correct": 1, "attempted": 2, "accuracy": 0.5}


def test_collect_quest_counts_unique_items(client, parent_a):
    ch = play_as(client, parent_a, add_child(client, parent_a, nickname="Lila Joy", age=6)["id"])
    complete_welcome(client, ch)
    assert client.post("/api/v1/child/quests/star-coin-hunt/accept", headers=ch).status_code == 201
    url = "/api/v1/child/quests/star-coin-hunt/actions"
    assert client.post(url, headers=ch, json={"type": "collect", "item": "star-coin-1"}).json()["result"] == "collected"
    assert client.post(url, headers=ch, json={"type": "collect", "item": "star-coin-1"}).json()["result"] == "already_collected"
    assert client.post(url, headers=ch, json={"type": "collect", "item": "ghost"}).json()["result"] == "not_part_of_this_step"
    assert client.post(url, headers=ch, json={"type": "collect", "item": "star-coin-2"}).json()["result"] == "collected"
    last = client.post(url, headers=ch, json={"type": "collect", "item": "star-coin-3"}).json()
    assert last["result"] == "quest_completed" and last["new_achievements"] == ["star-collector"]
    assert client.get("/api/v1/child/progress", headers=ch).json()["adventure"] == {"xp": 45, "stars": 3}


# ------------------------------------------------------------------ play time, avatar, Lumi
def test_daily_time_limit_is_enforced_by_the_server(client, parent_a):
    ch = play_as(client, parent_a, add_child(client, parent_a, nickname="Tara Lee", age=6, limit=10)["id"])
    assert client.get("/api/v1/child/session", headers=ch).json()["remaining_seconds"] == 600
    for _ in range(10):
        assert client.post("/api/v1/child/session/heartbeat", headers=ch, json={"seconds": 60}).status_code == 200
    blocked = client.post("/api/v1/child/session/heartbeat", headers=ch, json={"seconds": 60})
    assert blocked.status_code == 403 and blocked.json()["error"]["code"] == "time_limit_reached"
    assert client.post("/api/v1/child/quests/welcome-to-city/accept", headers=ch).json()["error"]["code"] == "time_limit_reached"


def test_avatar_options_are_validated_and_saved(client, parent_a):
    ch = play_as(client, parent_a, add_child(client, parent_a, nickname="Omar Syed", age=8)["id"])
    options = client.get("/api/v1/child/avatar-options", headers=ch).json()
    assert {"explorer", "artist", "scientist", "athlete"} <= set(options["presets"])
    assert "gender" not in str(options).lower()
    avatar = {"skin": "neon", "hair": "short", "hair_colour": "black", "top": "#e4644f", "bottom": "jeans",
              "accessory": "none"}
    assert client.put("/api/v1/child/avatar", headers=ch, json=avatar).json()["error"]["code"] == "invalid_avatar"
    avatar["skin"] = "deep"
    assert client.put("/api/v1/child/avatar", headers=ch, json=avatar).json()["avatar"]["skin"] == "deep"


def test_lumi_help_points_to_a_trusted_adult_and_stores_nothing(client, parent_a):
    ch = play_as(client, parent_a, add_child(client, parent_a, nickname="Priya Nair", age=10)["id"])
    body = client.post("/api/v1/child/help", headers=ch).json()
    assert "trust" in body["message"] and "grown-up" in body["note"]
    assert "message" not in client.get("/api/v1/child/progress", headers=ch).text


# ------------------------------------------------------------------ privacy: export, deletion
def test_export_then_delete_child_removes_everything(client, parent_a):
    child = add_child(client, parent_a, nickname="Sam Joseph", age=7)
    ch = play_as(client, parent_a, child["id"])
    complete_welcome(client, ch)
    export = client.get(f"/api/v1/parents/children/{child['id']}/export", headers=parent_a).json()
    assert export["profile"]["nickname"] == "Sam Joseph"
    assert len(export["quest_progress"]) == 1 and len(export["adventure_ledger"]) >= 1
    assert {c["kind"] for c in export["consents"]} == {"child_profile"}

    assert client.delete(f"/api/v1/parents/children/{child['id']}", headers=parent_a).status_code == 204
    assert client.get(f"/api/v1/parents/children/{child['id']}/export", headers=parent_a).status_code == 404
    assert client.get("/api/v1/child/me", headers=ch).status_code == 401


def test_deleting_parent_account_removes_children_and_access(client):
    headers = register(client, "parent.gone@example.test")
    child = add_child(client, headers, nickname="Ishaan Roy", age=11)
    ch = play_as(client, headers, child["id"])
    assert client.delete("/api/v1/parents/me", headers=headers).status_code == 204
    assert client.get("/api/v1/child/me", headers=ch).status_code == 401
    login = client.post("/api/v1/parents/login", json={"email": "parent.gone@example.test", "password": PASSWORD})
    assert login.status_code == 401


def test_parent_dashboard_summary_reflects_child_activity(client, parent_a):
    child = add_child(client, parent_a, nickname="Hana Mir", age=6)
    ch = play_as(client, parent_a, child["id"])
    complete_welcome(client, ch)
    summary = client.get(f"/api/v1/parents/children/{child['id']}/progress", headers=parent_a).json()
    assert summary["adventure"]["xp"] == 20
    assert summary["quests"] and any(q["id"] == "welcome-to-city" and q["status"] == "COMPLETED" for q in summary["quests"])
