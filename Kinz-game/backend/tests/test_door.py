"""The arcade stays shut until an operations ticket opens it."""

import os
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

os.environ["DATABASE_URL"] = "sqlite:///./test_arcade.db"
os.environ["PLAY_JWT_SECRET"] = "test-secret"
os.environ["SERVICE_TOKEN"] = "test-service"

from fastapi.testclient import TestClient
from jose import jwt

from app.config import get_settings
from app.main import create_app
from app.modules.door import DOOR_AUDIENCE, TICKET_TYPE

DOOR_SECRET = "test-door-secret"


def _ticket(secret: str = DOOR_SECRET, role: str = "operations") -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": "ops-1",
            "typ": TICKET_TYPE,
            "aud": DOOR_AUDIENCE,
            "role": role,
            "iat": now,
            "exp": now + timedelta(minutes=10),
        },
        secret,
        algorithm="HS256",
    )


@contextmanager
def _locked_client():
    os.environ["DOOR_REQUIRED"] = "true"
    os.environ["DOOR_SECRET"] = DOOR_SECRET
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as client:
            yield client
    finally:
        os.environ.pop("DOOR_REQUIRED", None)
        os.environ.pop("DOOR_SECRET", None)
        get_settings.cache_clear()


def test_locked_arcade_refuses_a_code_until_the_desk_opens():
    with _locked_client() as client:
        closed = client.get("/play/desk")
        assert closed.status_code == 200
        assert closed.json() == {"required": True, "open": False}

        blocked = client.post("/play/redeem", json={"code": "KINZDEMO"})
        assert blocked.status_code == 401

        expired = client.post("/play/door", json={"ticket": "not-a-ticket"})
        assert expired.status_code == 401

        opened = client.post("/play/door", json={"ticket": _ticket()})
        assert opened.status_code == 200, opened.text
        body = opened.json()
        assert list(body) == ["desk_token"]
        desk = body["desk_token"]

        status = client.get("/play/desk", headers={"X-Arcade-Door": desk})
        assert status.json()["open"] is True

        teacher = client.post(
            "/play/door",
            json={"ticket": _ticket(role="teacher")},
        )
        assert teacher.status_code == 401

        redeemed = client.post(
            "/play/redeem",
            json={"code": "KINZDEMO"},
            headers={"X-Arcade-Door": desk},
        )
        assert redeemed.status_code == 200, redeemed.text
        assert redeemed.json().get("mode") != "placement"
