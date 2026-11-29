"""Redeem buckets, service token, and the mission-creation seam."""

import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_arcade.db")
os.environ.setdefault("PLAY_JWT_SECRET", "test-secret")
os.environ.setdefault("SERVICE_TOKEN", "test-service")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.config import Settings, assert_deploy_secrets, get_settings
from app.database import Base, SessionLocal, engine
from app.main import create_app
from app.models import RedeemFailure
from app.modules.client_address import client_address
from app.modules.code_vault import CodeVault, RedeemErr
from app.seed_demo import DEMO_ITEMS


class _Peer:
    def __init__(self, host: str):
        self.host = host


class _Request:
    def __init__(self, host: str, headers: dict | None = None):
        self.client = _Peer(host)
        self.headers = headers or {}


def test_real_ip_is_honored_only_from_a_private_proxy():
    proxied = _Request("172.18.0.4", {"x-real-ip": "203.0.113.8"})
    assert client_address(proxied) == "203.0.113.8"

    direct = _Request("203.0.113.9", {"x-real-ip": "198.51.100.1"})
    assert client_address(direct) == "203.0.113.9"

    public = _Request("8.8.8.8", {"x-real-ip": "198.51.100.1"})
    assert client_address(public) == "8.8.8.8"

    missing = _Request("127.0.0.1", {})
    assert client_address(missing) == "127.0.0.1"

    junk = _Request("10.0.0.3", {"x-real-ip": "not-an-address"})
    assert client_address(junk) == "10.0.0.3"


def test_one_address_cannot_lock_the_others():
    Base.metadata.create_all(bind=engine)
    settings = get_settings().model_copy(
        update={"redeem_fail_limit": 2, "redeem_fail_global_limit": 10}
    )
    db = SessionLocal()
    try:
        db.execute(delete(RedeemFailure))
        db.commit()
        vault = CodeVault(db, settings)
        for _ in range(2):
            missed = vault.redeem("ZZZZZZZ", "203.0.113.10")
            assert isinstance(missed, RedeemErr)
            assert missed.reason == "not_found"
        locked = vault.redeem("ZZZZZZZ", "203.0.113.10")
        assert isinstance(locked, RedeemErr)
        assert locked.reason == "rate_limited"
        other = vault.redeem("ZZZZZZZ", "203.0.113.11")
        assert isinstance(other, RedeemErr)
        assert other.reason == "not_found"
    finally:
        db.rollback()
        db.execute(delete(RedeemFailure))
        db.commit()
        db.close()


def test_global_ceiling_stops_a_flood_of_distinct_addresses():
    Base.metadata.create_all(bind=engine)
    settings = get_settings().model_copy(
        update={"redeem_fail_limit": 5, "redeem_fail_global_limit": 3}
    )
    db = SessionLocal()
    try:
        db.execute(delete(RedeemFailure))
        db.commit()
        vault = CodeVault(db, settings)
        for i in range(3):
            missed = vault.redeem("ZZZZZZZ", f"203.0.113.{i}")
            assert isinstance(missed, RedeemErr)
            assert missed.reason == "not_found"
        flood = vault.redeem("ZZZZZZZ", "203.0.113.20")
        assert isinstance(flood, RedeemErr)
        assert flood.reason == "rate_limited"
    finally:
        db.rollback()
        db.execute(delete(RedeemFailure))
        db.commit()
        db.close()


def test_create_mission_ignores_a_chosen_code():
    playable = [item for item in DEMO_ITEMS if not item.get("practice_only")][:4]
    with TestClient(create_app()) as client:
        rejected = client.post(
            "/internal/missions",
            json={"focus": "grammar", "items": playable, "demo_code": "PICKED1"},
        )
        assert rejected.status_code == 401

        created = client.post(
            "/internal/missions",
            json={"focus": "grammar", "items": playable, "demo_code": "PICKED1"},
            headers={"X-Service-Token": get_settings().service_token},
        )
        assert created.status_code == 200, created.text
        body = created.json()
        assert body["code"] != "PICKED1"
        assert "demo_code" not in body


def test_locked_door_refuses_placeholder_secrets():
    placeholder = Settings(
        door_required=True,
        play_jwt_secret="dev-play-secret-change-me",
        service_token="a-real-service-token",
        door_secret="a-real-door-secret",
    )
    with pytest.raises(RuntimeError, match="PLAY_JWT_SECRET"):
        assert_deploy_secrets(placeholder)

    open_local = Settings(
        door_required=False,
        play_jwt_secret="dev-play-secret-change-me",
        service_token="dev-service-token-change-me",
    )
    assert_deploy_secrets(open_local)

    locked = Settings(
        door_required=True,
        play_jwt_secret="a-real-play-secret",
        service_token="a-real-service-token",
        door_secret="a-real-door-secret",
    )
    assert_deploy_secrets(locked)
