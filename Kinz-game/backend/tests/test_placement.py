"""Placement code: pick A1 or A2, no live marking, then a mark. A strong A1 opens A2."""

import os
from contextlib import contextmanager

os.environ["DATABASE_URL"] = "sqlite:///./test_arcade.db"
os.environ["PLAY_JWT_SECRET"] = "test-secret"
os.environ["SERVICE_TOKEN"] = "test-service"

from fastapi.testclient import TestClient

from app.main import create_app
from app.modules.placement import PAPER_SIZE, PASS_MARK, PLACEMENT_CODE, paper_items
from app.modules.placement_bank import BY_ID
from app.seed_demo import DEMO_CODE


def _keys(value, found: set[str]) -> None:
    if isinstance(value, dict):
        found.update(value.keys())
        for child in value.values():
            _keys(child, found)
    elif isinstance(value, list):
        for child in value:
            _keys(child, found)


@contextmanager
def _client():
    # Lifespan seeds the placement code. It only runs inside the context manager.
    with TestClient(create_app()) as client:
        yield client


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _open(client, level: str | None = None) -> dict:
    opened = client.post("/play/redeem", json={"code": PLACEMENT_CODE})
    assert opened.status_code == 200, opened.text
    body = opened.json()
    if level is None:
        return body
    chosen = client.post(
        "/play/placement/level",
        json={"level": level},
        headers=_auth(body["token"]),
    )
    assert chosen.status_code == 200, chosen.text
    return chosen.json()


def _answer_all(client, token: str, level: str) -> None:
    for item in paper_items(level):
        saved = client.post(
            "/play/placement",
            json={"item_id": item["id"], "choice": item["correct"], "cursor": 0},
            headers=_auth(token),
        )
        assert saved.status_code == 200, saved.text


def test_papers_are_short_disjoint_beginner_paths():
    a1 = [item["id"] for item in paper_items("a1")]
    a2 = [item["id"] for item in paper_items("a2")]
    assert len(a1) == PAPER_SIZE == 20
    assert len(a2) == 20
    assert set(a1).isdisjoint(a2)
    assert all(BY_ID[item_id]["paper"] == 1 for item_id in a1 + a2)
    assert PASS_MARK == 14


def test_redeem_hides_the_key_until_a_level_is_chosen():
    with _client() as client:
        data = _open(client)
        names: set[str] = set()
        _keys(data, names)
        assert "correct" not in names
        assert "expected" not in names
        assert data["mode"] == "placement"
        assert data["placement"]["level"] is None
        assert data["placement"]["questions"] == []
        assert [card["id"] for card in data["placement"]["levels"]] == ["a1", "a2"]
        assert data["run"]["status"] == "in_progress"

        chosen = client.post(
            "/play/placement/level",
            json={"level": "a1"},
            headers=_auth(data["token"]),
        )
        assert chosen.status_code == 200, chosen.text
        questions = chosen.json()["placement"]["questions"]
        assert len(questions) == 20
        assert questions[0]["number"] == 1
        assert "Test 1" not in questions[0]["section_label"]

        arcade = client.post("/play/redeem", json={"code": DEMO_CODE})
        assert arcade.status_code == 200, arcade.text
        assert arcade.json().get("mode") != "placement"
        assert arcade.json()["enemy"]


def test_answering_before_a_level_or_off_the_paper_is_refused():
    with _client() as client:
        opened = _open(client)
        early = client.post(
            "/play/placement",
            json={"item_id": "t1-21", "choice": "a", "cursor": 0},
            headers=_auth(opened["token"]),
        )
        assert early.status_code == 409

        chosen = _open(client, "a1")
        foreign = client.post(
            "/play/placement",
            json={"item_id": "t1-77", "choice": "a", "cursor": 0},
            headers=_auth(chosen["token"]),
        )
        assert foreign.status_code == 400
        locked = client.post(
            "/play/placement/level",
            json={"level": "a2"},
            headers=_auth(chosen["token"]),
        )
        assert locked.status_code == 409


def test_go_back_replaces_the_answer_and_skip_can_be_filled_later():
    with _client() as client:
        opened = _open(client, "a1")
        token = opened["token"]
        first = opened["placement"]["questions"][0]["id"]

        saved = client.post(
            "/play/placement",
            json={"item_id": first, "choice": "b", "skipped": False, "cursor": 0},
            headers=_auth(token),
        )
        assert saved.status_code == 200, saved.text
        saved = client.post(
            "/play/placement",
            json={"item_id": first, "choice": "a", "skipped": False, "cursor": 4},
            headers=_auth(token),
        )
        body = saved.json()
        assert body["placement"]["answers"][first] == {"choice": "a", "skipped": False}
        assert body["placement"]["cursor"] == 4
        names: set[str] = set()
        _keys(body, names)
        assert "correct" not in names

        skipped = client.post(
            "/play/placement",
            json={"item_id": first, "choice": None, "skipped": True, "cursor": 1},
            headers=_auth(token),
        )
        assert skipped.json()["placement"]["answers"][first] == {"choice": None, "skipped": True}

        filled = client.post(
            "/play/placement",
            json={"item_id": first, "choice": "c", "skipped": False, "cursor": 1},
            headers=_auth(token),
        )
        assert filled.json()["placement"]["answers"][first] == {"choice": "c", "skipped": False}


def test_each_redeem_is_a_new_sitting():
    with _client() as client:
        first = _open(client, "a2")
        item_id = first["placement"]["questions"][0]["id"]
        client.post(
            "/play/placement",
            json={"item_id": item_id, "choice": "d", "cursor": 0},
            headers=_auth(first["token"]),
        )
        second = _open(client)
        assert second["run"]["id"] != first["run"]["id"]
        assert second["placement"]["answers"] == {}
        assert second["placement"]["level"] is None

        resumed = client.get("/play/state", headers=_auth(first["token"]))
        assert resumed.status_code == 200, resumed.text
        assert resumed.json()["run"]["id"] == first["run"]["id"]
        assert resumed.json()["placement"]["level"] == "a2"
        assert resumed.json()["placement"]["answers"][item_id]["choice"] == "d"


def test_strong_a1_opens_a2_and_a_weak_a1_does_not():
    with _client() as client:
        opened = _open(client, "a1")
        token = opened["token"]
        _answer_all(client, token, "a1")
        finished = client.post("/play/placement/finish", headers=_auth(token))
        assert finished.status_code == 200, finished.text
        body = finished.json()
        report = body["placement"]["report"]
        assert body["placement"]["questions"] == []
        assert report["mark"] == 20
        assert report["total"] == 20
        assert report["passed"] is True
        assert report["level"] == "A1"
        assert report["offer_next"] == "a2"
        names: set[str] = set()
        _keys(body, names)
        assert "correct" not in names

        nxt = client.post("/play/placement/next", headers=_auth(body["token"]))
        assert nxt.status_code == 200, nxt.text
        opened_a2 = nxt.json()
        assert opened_a2["run"]["id"] != body["run"]["id"]
        assert opened_a2["placement"]["level"] == "a2"
        assert opened_a2["placement"]["answers"] == {}
        assert opened_a2["placement"]["questions"][0]["number"] == 1
        assert opened_a2["placement"]["report"] is None

        blocked = client.post(
            "/play/placement",
            json={"item_id": paper_items("a1")[0]["id"], "choice": "a", "cursor": 0},
            headers=_auth(opened_a2["token"]),
        )
        assert blocked.status_code == 400

        blank = _open(client, "a1")
        done = client.post("/play/placement/finish", headers=_auth(blank["token"]))
        report = done.json()["placement"]["report"]
        assert report["mark"] == 0
        assert report["passed"] is False
        assert report["offer_next"] is None
        assert report["unanswered"] == 20
        assert len(report["mistakes"]) == 20
        first = paper_items("a1")[0]
        assert report["mistakes"][0]["yours"] == "No answer"
        assert report["mistakes"][0]["answer"] == (
            f"{first['correct'].upper()}. {first['options']['abcd'.find(first['correct'])]}"
        )
        refused = client.post("/play/placement/next", headers=_auth(done.json()["token"]))
        assert refused.status_code == 409


def test_finished_report_names_each_miss_and_an_open_sitting_does_not():
    with _client() as client:
        opened = _open(client, "a1")
        token = opened["token"]
        paper = paper_items("a1")
        wrong = "b" if paper[0]["correct"] != "b" else "a"
        saved = client.post(
            "/play/placement",
            json={"item_id": paper[0]["id"], "choice": wrong, "cursor": 0},
            headers=_auth(token),
        )
        assert saved.status_code == 200, saved.text
        open_names: set[str] = set()
        _keys(saved.json(), open_names)
        assert "correct" not in open_names
        assert "mistakes" not in open_names
        assert saved.json()["placement"]["report"] is None

        client.post(
            "/play/placement",
            json={"item_id": paper[1]["id"], "choice": None, "skipped": True, "cursor": 1},
            headers=_auth(token),
        )
        for item in paper[2:]:
            client.post(
                "/play/placement",
                json={"item_id": item["id"], "choice": item["correct"], "cursor": 0},
                headers=_auth(token),
            )
        finished = client.post("/play/placement/finish", headers=_auth(token))
        assert finished.status_code == 200, finished.text
        body = finished.json()
        names: set[str] = set()
        _keys(body, names)
        assert "correct" not in names
        report = body["placement"]["report"]
        assert report["mark"] == 18
        assert [row["kind"] for row in report["mistakes"]] == ["wrong", "skipped"]
        assert report["mistakes"][0]["number"] == 1
        assert report["mistakes"][0]["prompt"] == paper[0]["prompt"]
        assert report["mistakes"][0]["yours"].startswith(wrong.upper() + ". ")
        assert report["mistakes"][0]["answer"].startswith(paper[0]["correct"].upper() + ". ")
        assert report["mistakes"][1]["yours"] == "Skipped"
        assert report["mistakes"][1]["section"] in {"Grammar", "Vocabulary", "Reading"}


def test_finish_hides_the_paper_and_a_second_finish_keeps_the_mark():
    with _client() as client:
        opened = _open(client, "a2")
        token = opened["token"]
        _answer_all(client, token, "a2")
        finished = client.post("/play/placement/finish", headers=_auth(token))
        report = finished.json()["placement"]["report"]
        assert report["mark"] == 20
        assert report["level"] == "A2"
        assert report["passed"] is True
        assert report["offer_next"] is None

        again = client.post("/play/placement/finish", headers=_auth(finished.json()["token"]))
        assert again.status_code == 200
        assert again.json()["placement"]["report"]["mark"] == 20

        blocked = client.post(
            "/play/placement",
            json={"item_id": paper_items("a2")[0]["id"], "choice": "a", "cursor": 0},
            headers=_auth(again.json()["token"]),
        )
        assert blocked.status_code == 409
        no_further = client.post("/play/placement/next", headers=_auth(again.json()["token"]))
        assert no_further.status_code == 409
