"""Revive exercises (mid-path) and post-run practice; owns restart gate.

A miss is one question, however many times it was answered wrong.
Each miss becomes at most one drill. The drill is a different example of
that skill, taken from pool items that are not on the fight path.
The fight prompt is asked again only when the pool has no other example.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Mission,
    PlayRun,
    PracticeItem,
    PracticeKind,
    PracticeSet,
    PracticeStatus,
    RunStatus,
)

# Short lab. Distinct skills share this budget; repeats never add slots.
MAX_DRILLS = 6


@dataclass(frozen=True)
class RestartDecision:
    allowed: bool
    reason: str  # ok | run_in_progress | downed | practice_open | max_runs


def _snapshot_by_id(mission: Mission) -> dict[str, dict]:
    snap = mission.content_snapshot or {}
    pool = snap.get("pool") or snap.get("items") or []
    return {str(it["id"]): it for it in pool if isinstance(it, dict) and it.get("id")}


def _expected_from_item(item: dict) -> str:
    answer = item.get("answer", item.get("expected", ""))
    if item.get("type") == "mcq" and "correct" in item and item.get("options"):
        opts = item["options"]
        idx = item["correct"]
        if isinstance(idx, int) and 0 <= idx < len(opts):
            return str(opts[idx])
    if isinstance(answer, list):
        return str(answer[0]) if answer else ""
    return str(answer)


def _skill_of(item: dict) -> str:
    return str(item.get("skill_tag") or item.get("skill") or "")


def _prompt_of(item) -> str:
    if isinstance(item, dict):
        return str(item.get("prompt") or "").strip()
    return str(getattr(item, "prompt", "") or "").strip()


def unique_misses(rows) -> list:
    """One row per missed question. The latest wrong attempt is kept."""
    by_id: dict[str, object] = {}
    order: list[str] = []
    for ri in sorted(rows, key=lambda row: getattr(row, "id", 0) or 0):
        if getattr(ri, "correct", False):
            continue
        iid = str(ri.item_id)
        if iid not in by_id:
            order.append(iid)
        by_id[iid] = ri
    return [by_id[iid] for iid in order]


def latest_miss(rows) -> list:
    """The question that was missed most recently, or nothing."""
    wrong = [ri for ri in rows if not getattr(ri, "correct", False)]
    if not wrong:
        return []
    return [max(wrong, key=lambda row: getattr(row, "id", 0) or 0)]


def select_drills(
    misses: list,
    pool: list[dict],
    path_ids: set[str],
    by_id: dict[str, dict],
    focus: str,
) -> list[tuple[dict, str]]:
    """
    Drills for these misses.

    Repeated wrong answers on one question do not add drills.
    A drill is another example of the same skill that is not on the fight
    path. When none exists, each distinct missed question is asked once.
    """
    grouped: dict[str, list] = {}
    skill_order: list[str] = []
    for ri in misses:
        skill = str(getattr(ri, "skill_tag", "") or focus or "")
        if skill not in grouped:
            grouped[skill] = []
            skill_order.append(skill)
        grouped[skill].append(ri)

    used_ids: set[str] = set()
    used_prompts: set[str] = set()
    drills: list[tuple[dict, str]] = []

    def remember(src: dict, source: str) -> bool:
        if len(drills) >= MAX_DRILLS:
            return False
        iid = str(src.get("id") or "")
        prompt = str(src.get("prompt") or "").strip()
        if not iid or not prompt or iid in used_ids or prompt in used_prompts:
            return False
        used_ids.add(iid)
        used_prompts.add(prompt)
        drills.append((src, source))
        return True

    for skill in skill_order:
        group = grouped[skill]
        missed_ids = {str(ri.item_id) for ri in group}
        missed_prompts = {_prompt_of(ri) for ri in group}
        fresh = [
            it
            for it in pool
            if isinstance(it, dict)
            and _skill_of(it) == skill
            and str(it.get("id") or "") not in path_ids
            and str(it.get("id") or "") not in missed_ids
            and str(it.get("prompt") or "").strip() not in missed_prompts
        ]
        added = 0
        for src in fresh:
            if added >= len(group):
                break
            if remember(src, "variant"):
                added += 1
        if added:
            continue
        for ri in group:
            src = by_id.get(str(ri.item_id)) or {
                "id": ri.item_id,
                "prompt": ri.prompt,
                "type": ri.item_type,
                "answer": ri.expected,
                "skill_tag": getattr(ri, "skill_tag", "") or focus,
            }
            remember(src, "missed")
    return drills


class RemediationEngine:
    def __init__(self, db: Session):
        self.db = db

    def open_practice(self, run_id: str) -> PracticeSet | None:
        return self.db.scalar(
            select(PracticeSet)
            .options(joinedload(PracticeSet.items))
            .where(
                PracticeSet.run_id == run_id,
                PracticeSet.status == PracticeStatus.open.value,
            )
            .order_by(PracticeSet.created_at.desc())
            .limit(1)
        )

    def _pool(self, mission: Mission) -> tuple[list[dict], set[str], dict[str, dict]]:
        snap = mission.content_snapshot or {}
        pool: list[dict] = list(snap.get("pool") or snap.get("items") or [])
        path_ids = {
            str(it.get("id"))
            for it in (snap.get("items") or [])
            if isinstance(it, dict) and it.get("id")
        }
        return pool, path_ids, _snapshot_by_id(mission)

    def _drills_for(self, misses: list, mission: Mission) -> list[tuple[dict, str]]:
        pool, path_ids, by_id = self._pool(mission)
        return select_drills(misses, pool, path_ids, by_id, mission.focus)

    def _add_drill(self, practice: PracticeSet, src: dict, source: str, mission: Mission) -> None:
        if "answer" in src or "correct" in src:
            expected = _expected_from_item(src)
        else:
            expected = str(src.get("expected") or "")
        self.db.add(
            PracticeItem(
                practice_set_id=practice.id,
                item_id=str(src.get("id", "revive-1")),
                prompt=str(src.get("prompt", "")),
                item_type=str(src.get("type", "fill")),
                options=src.get("options"),
                expected=expected,
                skill_tag=str(src.get("skill_tag") or mission.focus),
                source=source,
            )
        )

    def _fill_practice(self, practice: PracticeSet, drills: list[tuple[dict, str]], mission: Mission) -> None:
        if not drills:
            drills = [
                (
                    {
                        "id": "revive-1",
                        "type": "fill",
                        "prompt": "Write the verb: She ___ (go) to school.",
                        "answer": "goes",
                        "skill_tag": mission.focus,
                    },
                    "variant",
                )
            ]
        for src, source in drills:
            self._add_drill(practice, src, source, mission)

    def build_revive_exercise(self, run: PlayRun, mission: Mission) -> PracticeSet:
        """One drill after a knockout. Same skill, different example when the pool has one."""
        practice = PracticeSet(
            id=str(uuid.uuid4()),
            run_id=run.id,
            mission_id=mission.id,
            kind=PracticeKind.revive.value,
            status=PracticeStatus.open.value,
        )
        self.db.add(practice)
        self.db.flush()
        self._fill_practice(practice, self._drills_for(latest_miss(run.items), mission), mission)
        self.db.flush()
        return practice

    def build_practice_for_run(self, run: PlayRun, mission: Mission) -> PracticeSet | None:
        """Post-run practice from distinct misses. Repeated attempts do not copy the question."""
        misses = unique_misses(run.items)
        if not misses:
            return None

        practice = PracticeSet(
            id=str(uuid.uuid4()),
            run_id=run.id,
            mission_id=mission.id,
            kind=PracticeKind.post_run.value,
            status=PracticeStatus.open.value,
        )
        self.db.add(practice)
        self.db.flush()
        self._fill_practice(practice, self._drills_for(misses, mission), mission)
        self.db.flush()
        return practice

    def reshape_open_set(self, practice: PracticeSet, run: PlayRun, mission: Mission) -> None:
        """
        Rewrite an open set that still repeats a fight question.

        Cleared sets stay as the student left them. Used when demo content
        gains fresh examples after a set was already built.
        """
        if practice.status != PracticeStatus.open.value:
            return
        misses = (
            latest_miss(run.items)
            if practice.kind == PracticeKind.revive.value
            else unique_misses(run.items)
        )
        drills = self._drills_for(misses, mission)
        desired = [str(src.get("id")) for src, _ in drills]
        current = [pi.item_id for pi in sorted(practice.items or [], key=lambda pi: pi.id or 0)]
        if current == desired and len(current) == len(set(current)):
            return
        for pi in list(practice.items or []):
            self.db.delete(pi)
        self.db.flush()
        self._fill_practice(practice, drills, mission)
        self.db.flush()
        self.db.expire(practice, ["items"])

    def restart_decision(self, mission: Mission) -> RestartDecision:
        runs = list(
            self.db.scalars(
                select(PlayRun)
                .where(PlayRun.mission_id == mission.id)
                .order_by(PlayRun.run_number.desc())
            )
        )
        if not runs:
            return RestartDecision(allowed=True, reason="ok")

        latest = runs[0]
        if latest.status == RunStatus.in_progress.value:
            return RestartDecision(allowed=False, reason="run_in_progress")
        if latest.status == RunStatus.downed.value:
            return RestartDecision(allowed=False, reason="downed")

        if len(runs) >= mission.max_runs:
            return RestartDecision(allowed=False, reason="max_runs")

        open_p = self.open_practice(latest.id)
        if open_p and open_p.kind == PracticeKind.post_run.value:
            return RestartDecision(allowed=False, reason="practice_open")

        return RestartDecision(allowed=True, reason="ok")

    def mark_practice_cleared(self, practice: PracticeSet) -> None:
        practice.status = PracticeStatus.cleared.value
        practice.cleared_at = datetime.now(timezone.utc)
        self.db.flush()
