"""Build an immutable mission content snapshot from a teacher payload."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Mission, MissionFocus
from app.modules.code_vault import CodeVault


class MissionFactoryError(ValueError):
    pass


def _normalize_items(items: list[dict[str, Any]], focus: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for i, raw in enumerate(items):
        if not isinstance(raw, dict):
            continue
        prompt = (raw.get("prompt") or raw.get("q") or "").strip()
        if not prompt:
            continue
        item_type = (raw.get("type") or "fill").lower()
        item_id = str(raw.get("id") or f"{focus}-{i+1}")
        answer = raw.get("answer", raw.get("a", raw.get("expected", "")))
        skill = str(raw.get("skill_tag") or raw.get("skill") or focus)
        entry: dict[str, Any] = {
            "id": item_id,
            "type": item_type,
            "prompt": prompt,
            "answer": answer,
            "skill_tag": skill,
        }
        if raw.get("options"):
            entry["options"] = list(raw["options"])
        if "correct" in raw:
            entry["correct"] = raw["correct"]
        # Practice examples stay in the pool and off the fight path.
        if raw.get("practice_only"):
            entry["practice_only"] = True
        out.append(entry)
    return out


def build_content_snapshot(
    *,
    focus: str,
    items: list[dict[str, Any]],
    theme: str = "",
    unit_label: str = "",
) -> dict[str, Any]:
    """
    Split a teacher payload into the fight path and the full pool.

    `practice_only` items are drills. They are not enemies. Extra items past
    the path cap stay in the pool the same way, so practice can ask a new
    example instead of repeating the fight.
    """
    try:
        focus_val = MissionFocus(focus).value
    except ValueError as exc:
        raise MissionFactoryError(f"invalid focus: {focus}") from exc

    normalized = _normalize_items(items, focus_val)
    play_items = [it for it in normalized if not it.get("practice_only")][:12]
    if len(play_items) < 4:
        raise MissionFactoryError(
            "not enough content: need at least 4 playable items for this focus"
        )
    return {
        "focus": focus_val,
        "theme": theme or "",
        "unit_label": unit_label or "",
        "items": play_items,
        "pool": normalized,
    }


class MissionFactory:
    """Creates missions with snapshotted items and an access code."""

    def __init__(self, db: Session, settings: Settings):
        self.db = db
        self.settings = settings
        self.codes = CodeVault(db, settings)

    def create(
        self,
        *,
        focus: str,
        items: list[dict[str, Any]],
        theme: str = "",
        unit_label: str = "",
        student_display_name: str = "",
        session_id: str | None = None,
        student_id: str | None = None,
        lesson_id: str | None = None,
        curriculum: str | None = None,
        max_runs: int | None = None,
        demo_code: str | None = None,
    ) -> tuple[Mission, str]:
        snapshot = build_content_snapshot(
            focus=focus,
            items=items,
            theme=theme,
            unit_label=unit_label,
        )
        mission_id = str(uuid.uuid4())
        expires = datetime.now(timezone.utc) + timedelta(days=self.settings.code_ttl_days)
        mission = Mission(
            id=mission_id,
            focus=snapshot["focus"],
            theme=theme or "",
            unit_label=unit_label or "",
            student_display_name=student_display_name or "",
            session_id=session_id,
            student_id=student_id,
            lesson_id=lesson_id,
            curriculum=curriculum,
            content_snapshot=snapshot,
            expires_at=expires,
            max_runs=max_runs or self.settings.max_runs_per_mission,
        )
        self.db.add(mission)
        self.db.flush()
        plaintext = self.codes.issue_for_mission(mission, plaintext=demo_code)
        return mission, plaintext
