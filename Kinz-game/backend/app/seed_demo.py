"""Seed a demo grammar mission with a known code for local playtesting."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.models import AccessCode, Mission, PlayRun, PracticeSet, PracticeStatus
from app.modules.code_vault import CodeVault, _hash_code
from app.modules.mission_factory import MissionFactory, build_content_snapshot
from app.modules.placement import PLACEMENT_CODE, placement_snapshot
from app.modules.remediation import RemediationEngine

DEMO_CODE = "KINZDEMO"
DEMO_ITEMS = [
    {
        "id": "g1",
        "type": "mcq",
        "prompt": "She ___ to school every day.",
        "options": ["go", "goes", "going", "gone"],
        "correct": 1,
        "skill_tag": "present_simple",
    },
    {
        "id": "g2",
        "type": "fill",
        "prompt": "I ___ (be) happy today. (Write the correct form of be)",
        "answer": ["am", "I'm"],
        "skill_tag": "be_verb",
    },
    {
        "id": "g3",
        "type": "mcq",
        "prompt": "Choose the correct sentence.",
        "options": [
            "He don't like apples.",
            "He doesn't like apples.",
            "He not likes apples.",
            "He no like apples.",
        ],
        "correct": 1,
        "skill_tag": "present_simple",
    },
    {
        "id": "g4",
        "type": "fill",
        "prompt": "They ___ (play) football now.",
        "answer": ["are playing", "They're playing"],
        "skill_tag": "present_continuous",
    },
    {
        "id": "g5",
        "type": "mcq",
        "prompt": "There ___ two cats in the garden.",
        "options": ["is", "are", "be", "was"],
        "correct": 1,
        "skill_tag": "there_is_are",
    },
    {
        "id": "g6",
        "type": "fill",
        "prompt": "We ___ (not / watch) TV at the moment.",
        "answer": ["are not watching", "aren't watching"],
        "skill_tag": "present_continuous",
    },
    {
        "id": "g7",
        "type": "mcq",
        "prompt": "___ you like pizza?",
        "options": ["Does", "Do", "Is", "Are"],
        "correct": 1,
        "skill_tag": "present_simple",
    },
    {
        "id": "g8",
        "type": "fill",
        "prompt": "My brother ___ (have) a new bike.",
        "answer": ["has"],
        "skill_tag": "present_simple",
    },
    # Off the fight path. Practice asks these instead of repeating an enemy.
    {
        "id": "p-ps-1",
        "type": "fill",
        "prompt": "My uncle ___ (work) in a bank.",
        "answer": ["works"],
        "skill_tag": "present_simple",
        "practice_only": True,
    },
    {
        "id": "p-ps-2",
        "type": "mcq",
        "prompt": "She ___ coffee every morning.",
        "options": ["drink", "drinks", "drinking", "is drink"],
        "correct": 1,
        "skill_tag": "present_simple",
        "practice_only": True,
    },
    {
        "id": "p-be-1",
        "type": "fill",
        "prompt": "The books ___ (be) on the table.",
        "answer": ["are"],
        "skill_tag": "be_verb",
        "practice_only": True,
    },
    {
        "id": "p-pc-1",
        "type": "fill",
        "prompt": "Listen! The birds ___ (sing) outside.",
        "answer": ["are singing"],
        "skill_tag": "present_continuous",
        "practice_only": True,
    },
    {
        "id": "p-there-1",
        "type": "mcq",
        "prompt": "There ___ some water in the bottle.",
        "options": ["are", "is", "be", "were"],
        "correct": 1,
        "skill_tag": "there_is_are",
        "practice_only": True,
    },
]


def _refresh_demo_content(db, mission: Mission) -> None:
    """Keep KINZDEMO's fight path and give practice a fresh example per skill."""
    mission.content_snapshot = build_content_snapshot(
        focus="grammar",
        items=DEMO_ITEMS,
        theme=mission.theme or "Present simple & continuous",
        unit_label=mission.unit_label or "Demo Unit",
    )
    db.flush()
    remediation = RemediationEngine(db)
    open_sets = (
        db.scalars(
            select(PracticeSet)
            .options(joinedload(PracticeSet.items))
            .where(
                PracticeSet.mission_id == mission.id,
                PracticeSet.status == PracticeStatus.open.value,
            )
        )
        .unique()
        .all()
    )
    for practice in open_sets:
        run = db.scalar(
            select(PlayRun)
            .options(joinedload(PlayRun.items))
            .where(PlayRun.id == practice.run_id)
        )
        if run:
            remediation.reshape_open_set(practice, run, mission)


def _ensure_placement(db) -> None:
    """Shared classroom code. Each redeem opens a new sitting, so max_runs stays high."""
    settings = get_settings()
    code_hash = _hash_code(PLACEMENT_CODE, settings.play_jwt_secret)
    if db.scalar(select(AccessCode).where(AccessCode.code_hash == code_hash)):
        return
    mission = Mission(
        id=str(uuid.uuid4()),
        focus="placement",
        theme="English placement",
        unit_label="Grammar, vocabulary, and reading",
        student_display_name="",
        content_snapshot=placement_snapshot(),
        expires_at=datetime.now(timezone.utc) + timedelta(days=365),
        max_runs=100_000,
    )
    db.add(mission)
    db.flush()
    CodeVault(db, settings).issue_for_mission(mission, plaintext=PLACEMENT_CODE)


def _revoke_demo(db, settings) -> None:
    """The published demo code must not stay playable on a locked deployment."""
    code_hash = _hash_code(DEMO_CODE, settings.play_jwt_secret)
    row = db.scalar(select(AccessCode).where(AccessCode.code_hash == code_hash))
    if not row:
        return
    mission = db.get(Mission, row.mission_id)
    if mission:
        mission.revoked = True


def seed_demo(*, include_demo: bool = True) -> str | None:
    """Placement always. KINZDEMO only when this boot is a local demo.

    A production boot passes include_demo=False. That leaves the classroom
    placement code and revokes KINZDEMO if an older boot created it.
    """
    Base.metadata.create_all(bind=engine)
    settings = get_settings()
    db = SessionLocal()
    try:
        if not include_demo:
            _revoke_demo(db, settings)
            _ensure_placement(db)
            db.commit()
            return None

        code_hash = _hash_code(DEMO_CODE, settings.play_jwt_secret)
        row = db.scalar(select(AccessCode).where(AccessCode.code_hash == code_hash))
        if row:
            mission = db.get(Mission, row.mission_id)
            if mission:
                mission.revoked = False
                _refresh_demo_content(db, mission)
            _ensure_placement(db)
            db.commit()
            return DEMO_CODE

        factory = MissionFactory(db, settings)
        _mission, code = factory.create(
            focus="grammar",
            items=DEMO_ITEMS,
            theme="Present simple & continuous",
            unit_label="Demo Unit",
            student_display_name="Demo Student",
            demo_code=DEMO_CODE,
        )
        _ensure_placement(db)
        db.commit()
        return code
    finally:
        db.close()


if __name__ == "__main__":
    print(seed_demo())
