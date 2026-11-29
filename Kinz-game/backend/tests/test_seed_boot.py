"""Production boot keeps the classroom placement code and retires KINZDEMO."""

import os
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_arcade.db")
os.environ.setdefault("PLAY_JWT_SECRET", "test-secret")
os.environ.setdefault("SERVICE_TOKEN", "test-service")

from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.database import SessionLocal
from app.main import create_app
from app.modules.code_vault import CodeVault, RedeemErr
from app.modules.placement import PLACEMENT_CODE
from app.seed_demo import DEMO_CODE, seed_demo


def test_demo_mission_is_on_for_a_local_boot():
    assert Settings.model_fields["seed_demo_mission"].default is True


def test_production_compose_leaves_the_demo_mission_off():
    compose = Path(__file__).resolve().parents[2] / "docker-compose.prod.yml"
    text = compose.read_text()
    assert 'SEED_DEMO_MISSION: "false"' in text


def test_production_boot_revokes_the_published_demo_code(capsys):
    get_settings.cache_clear()
    seed_demo()
    os.environ["SEED_DEMO_MISSION"] = "false"
    os.environ["RESET_SCHEMA"] = "false"
    get_settings.cache_clear()
    try:
        with TestClient(create_app()):
            pass
        logged = capsys.readouterr().out
        assert DEMO_CODE not in logged
        assert PLACEMENT_CODE not in logged

        db = SessionLocal()
        try:
            vault = CodeVault(db, get_settings())
            missed = vault.redeem(DEMO_CODE, "203.0.113.77")
            assert isinstance(missed, RedeemErr)
            assert missed.reason == "revoked"
            placed = vault.redeem(PLACEMENT_CODE, "203.0.113.78")
            assert not isinstance(placed, RedeemErr)
        finally:
            db.close()
    finally:
        os.environ.pop("SEED_DEMO_MISSION", None)
        os.environ.pop("RESET_SCHEMA", None)
        get_settings.cache_clear()
        seed_demo()
