"""Integration: path combat — hits, death, revive, continue."""

import os

os.environ["DATABASE_URL"] = "sqlite:///./test_arcade.db"
os.environ["PLAY_JWT_SECRET"] = "test-secret"
os.environ["SERVICE_TOKEN"] = "test-service"

from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import create_app
from app.seed_demo import DEMO_CODE, DEMO_ITEMS, seed_demo


def setup_module():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_demo()


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _correct(item):
    if item.get("type") == "mcq":
        return str(item["options"][item["correct"]])
    ans = item["answer"]
    return str(ans[0] if isinstance(ans, list) else ans)


BY_ID = {it["id"]: it for it in DEMO_ITEMS}


def test_three_hits_then_revive_then_defeat():
    app = create_app()
    client = TestClient(app)

    r = client.post("/play/redeem", json={"code": DEMO_CODE})
    assert r.status_code == 200, r.text
    data = r.json()
    token = data["token"]
    enemy = data["enemy"]
    assert enemy
    assert data["run"]["souls"] == 3

    missed_id = enemy["id"]
    missed_prompt = enemy["prompt"]

    # Three wrong answers → downed
    for i in range(3):
        r = client.post(
            "/play/answer",
            json={"item_id": enemy["id"], "answer": "WRONG"},
            headers=_auth(token),
        )
        assert r.status_code == 200, r.text
        data = r.json()
        token = data["token"]
        if i < 2:
            assert data["event"] == "hit"
            assert data["run"]["souls"] == 2 - i
            assert data["last_result"] == {"correct": False}
            assert "answer" not in data["enemy"] and "correct" not in data["enemy"]
            enemy = data["enemy"]
        else:
            assert data["event"] == "downed"
            assert data["run"]["status"] == "downed"
            assert data["last_result"] == {"correct": False}
            assert data["practice"]["kind"] == "revive"
            assert data["practice"]["status"] == "open"
            for item in data["practice"]["items"]:
                assert "expected" not in item and "answer" not in item

    practice = data["practice"]
    assert len(practice["items"]) == 1
    assert practice["items"][0]["item_id"] != missed_id
    assert practice["items"][0]["prompt"] != missed_prompt
    by_id = BY_ID
    pi = practice["items"][0]
    src = by_id.get(pi["item_id"], DEMO_ITEMS[0])
    if src.get("type") == "mcq":
        ans = src["options"][src["correct"]]
    else:
        ans = src.get("answer")
        if isinstance(ans, list):
            ans = ans[0]

    r = client.post(
        f"/play/practice/{practice['id']}/submit",
        json={"answers": [{"practice_item_id": pi["practice_item_id"], "answer": str(ans)}]},
        headers=_auth(token),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["cleared"] is True
    assert body["run"]["status"] == "in_progress"
    assert body["run"]["souls"] >= 1
    assert body["enemy"]
    token = body["token"]
    enemy = body["enemy"]

    # Defeat current enemy with correct answer from demo bank
    src = by_id[enemy["id"]]
    if src.get("type") == "mcq":
        ans = src["options"][src["correct"]]
    else:
        ans = src["answer"][0] if isinstance(src["answer"], list) else src["answer"]

    r = client.post(
        "/play/answer",
        json={"item_id": enemy["id"], "answer": str(ans)},
        headers=_auth(token),
    )
    assert r.status_code == 200, r.text
    assert r.json()["event"] in ("defeated", "path_cleared")
    assert r.json()["run"]["cursor"] >= 1 or r.json()["run"]["status"] == "finished"


def test_repeated_wrong_answers_do_not_copy_the_exercise():
    """Missing one enemy several times must not list that prompt again and again."""
    from types import SimpleNamespace

    from app.config import get_settings
    from app.database import SessionLocal
    from app.modules.mission_factory import MissionFactory
    from app.modules.remediation import select_drills, unique_misses

    def miss(iid, prompt, skill, n):
        return SimpleNamespace(
            id=n,
            item_id=iid,
            prompt=prompt,
            item_type="mcq",
            expected="goes",
            skill_tag=skill,
            correct=False,
        )

    g1 = "She ___ to school every day."
    g3 = "Choose the correct sentence."
    collapsed = unique_misses(
        [
            miss("g1", g1, "present_simple", 1),
            miss("g1", g1, "present_simple", 2),
            miss("g1", g1, "present_simple", 3),
            miss("g3", g3, "present_simple", 4),
        ]
    )
    assert [ri.item_id for ri in collapsed] == ["g1", "g3"]
    path_ids = {it["id"] for it in DEMO_ITEMS if not it.get("practice_only")}
    drills = select_drills(collapsed, DEMO_ITEMS, path_ids, BY_ID, "grammar")
    ids = [src["id"] for src, _ in drills]
    prompts = [src["prompt"] for src, _ in drills]
    assert ids == ["p-ps-1", "p-ps-2"]
    assert g1 not in prompts and g3 not in prompts
    assert len(prompts) == len(set(prompts))

    db = SessionLocal()
    try:
        _mission, code = MissionFactory(db, get_settings()).create(
            focus="grammar",
            items=DEMO_ITEMS,
            theme="repeat check",
            demo_code="KINZDUP1",
        )
        db.commit()
    finally:
        db.close()

    client = TestClient(create_app())
    r = client.post("/play/redeem", json={"code": code})
    assert r.status_code == 200, r.text
    data = r.json()
    token = data["token"]
    fight_ids = [it["id"] for it in data["items"]]
    assert fight_ids == ["g1", "g2", "g3", "g4", "g5", "g6", "g7", "g8"]
    enemy = data["enemy"]
    missed_prompt = enemy["prompt"]

    for _ in range(2):
        r = client.post(
            "/play/answer",
            json={"item_id": enemy["id"], "answer": "WRONG"},
            headers=_auth(token),
        )
        assert r.status_code == 200, r.text
        data = r.json()
        token = data["token"]
        assert data["event"] == "hit"
        assert data["last_result"] == {"correct": False}
        assert data["enemy"]["prompt"] == missed_prompt

    while data["run"]["status"] == "in_progress":
        enemy = data["enemy"]
        r = client.post(
            "/play/answer",
            json={"item_id": enemy["id"], "answer": _correct(BY_ID[enemy["id"]])},
            headers=_auth(token),
        )
        assert r.status_code == 200, r.text
        data = r.json()
        token = data["token"]

    assert data["event"] == "path_cleared"
    assert data["mistakes"][0]["expected"]
    prompts = [it["prompt"] for it in data["practice"]["items"]]
    assert prompts == ["My uncle ___ (work) in a bank."]
    assert missed_prompt not in prompts
    assert len(data["mistakes"]) == 1
    assert data["mistakes"][0]["prompt"] == missed_prompt
    assert data["mistakes"][0]["student_answer"] == "WRONG"

    again = client.get("/play/state", headers=_auth(token))
    assert again.status_code == 200, again.text
    assert again.json()["mistakes"][0]["prompt"] == missed_prompt
    assert again.json()["mistakes"][0]["expected"]
