"""One placement code, then an A1 or A2 path. The mark waits until the end.

The bank still holds both Pearson papers, including the listening numbers that
start at 21. A sitting does not use that whole exam. The student picks one
level. Each level is 20 questions from Test 1 (the paper that actually covers
beginner and elementary). Test 2 stays in the bank for a later level.

A mark of PASS_MARK or more on A1 opens A2 without a new code. A weaker A1
does not. A2 can also be chosen at the start, when A1 is already secure.

Nothing in the public state says whether an answer was right while the
sitting is still open. The key stays in the bank until finish. The finished
report then lists each miss: the question, what the player chose, and the
right option. Blank and skipped items do not add to the mark.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Mission, PlayRun, RunStatus
from app.modules.placement_bank import BY_ID, PASSAGES

PLACEMENT_CODE = "KINZ-PLACEMENT"
PLACEMENT_TTL_MINUTES = 240
PAPER_SIZE = 20
# 14/20 is 70%. That is the "good mark" that opens the next level.
PASS_MARK = 14

# Test 1 item ids, grammar then vocabulary then reading.
# A1 is the earlier, everyday language. A2 is the elementary slice of the
# same paper. The lists are disjoint so a continue-to-A2 sitting is all new.
_A1_IDS = (
    "t1-21", "t1-22", "t1-23", "t1-24", "t1-28",
    "t1-29", "t1-32", "t1-33", "t1-34", "t1-35",
    "t1-51", "t1-52", "t1-53", "t1-54", "t1-55", "t1-56", "t1-57",
    "t1-71", "t1-72", "t1-73",
)
_A2_IDS = (
    "t1-25", "t1-26", "t1-30", "t1-31", "t1-36",
    "t1-41", "t1-43", "t1-45", "t1-48", "t1-50",
    "t1-58", "t1-59", "t1-60", "t1-62", "t1-63", "t1-64",
    "t1-77", "t1-78", "t1-79", "t1-80",
)

_LEVELS = {
    "a1": {
        "code": "A1",
        "name": "Beginner",
        "ids": _A1_IDS,
        "next": "a2",
        "detail": (
            "Beginner grammar, everyday words, and a short email. "
            f"{PASS_MARK} or more opens A2."
        ),
    },
    "a2": {
        "code": "A2",
        "name": "Elementary",
        "ids": _A2_IDS,
        "next": None,
        "detail": "Elementary grammar, wider vocabulary, and a short story. Start here when A1 is already secure.",
    },
}

_SECTION_LABEL = {
    "grammar": "Grammar",
    "vocabulary": "Vocabulary",
    "reading": "Reading",
}

INTRO = (
    "Choose A1 or A2. Each path is 20 questions, and nothing is marked right or wrong while you play. "
    f"A mark of {PASS_MARK} or more on A1 opens A2, so a strong beginner result can go straight on. "
    "You can also start on A2 when that level is already secure."
)


def placement_snapshot() -> dict:
    """Mission payload. The question key is not stored here."""
    return {"mode": "placement", "title": "English placement"}


def paper_items(level: str | None) -> list[dict]:
    """Items for one level, in play order. Unknown levels are empty."""
    meta = _LEVELS.get(level or "")
    if not meta:
        return []
    return [BY_ID[item_id] for item_id in meta["ids"]]


def level_cards() -> list[dict]:
    """What the player sees before a path is chosen. No questions, no key."""
    return [
        {
            "id": key,
            "code": meta["code"],
            "name": meta["name"],
            "questions": len(meta["ids"]),
            "pass_mark": PASS_MARK,
            "detail": meta["detail"],
        }
        for key, meta in _LEVELS.items()
    ]


def build_report(answers: dict | None, level: str | None) -> dict:
    """Grade one chosen path. Skips and blanks score nothing."""
    meta = _LEVELS[level]
    stored = answers or {}
    buckets: dict[str, list[int]] = {
        "grammar": [0, 0],
        "vocabulary": [0, 0],
        "reading": [0, 0],
    }
    correct = 0
    skipped = 0
    unanswered = 0

    for item in paper_items(level):
        entry = stored.get(item["id"]) or {}
        choice = (entry.get("choice") or "").strip().lower()
        buckets[item["section"]][1] += 1
        if not choice:
            if entry.get("skipped"):
                skipped += 1
            else:
                unanswered += 1
            continue
        if choice == item["correct"]:
            correct += 1
            buckets[item["section"]][0] += 1

    passed = correct >= PASS_MARK
    nxt = meta["next"] if passed else None
    if passed and nxt:
        summary = f"Good mark. {_LEVELS[nxt]['code']} is open."
    elif passed:
        summary = f"Good {meta['code']} mark."
    else:
        summary = f"Below {PASS_MARK}. This mark does not open the next level."
    summary += " Blank and skipped questions do not add to the mark."

    sections = [
        {"id": key, "label": label, "mark": buckets[key][0], "total": buckets[key][1]}
        for key, label in (("grammar", "Grammar"), ("vocabulary", "Vocabulary"), ("reading", "Reading"))
        if buckets[key][1]
    ]
    return {
        "mark": correct,
        "total": PAPER_SIZE,
        "percent": round(100 * correct / PAPER_SIZE),
        "skipped": skipped,
        "unanswered": unanswered,
        "passed": passed,
        "pass_mark": PASS_MARK,
        "level": meta["code"],
        "level_id": level,
        "level_name": meta["name"],
        "offer_next": nxt,
        "summary": summary,
        "sections": sections,
        "mistakes": _mistakes(stored, level),
    }


def _mistakes(stored: dict, level: str | None) -> list[dict]:
    """Questions that did not score, in play order.

    The right option is named here because this list is only attached to a
    finished report. The field is ``answer``, never ``correct``, so the bank
    key does not become a response field.
    """
    misses: list[dict] = []
    for index, item in enumerate(paper_items(level)):
        entry = stored.get(item["id"]) or {}
        choice = (entry.get("choice") or "").strip().lower()
        right = str(item["correct"])
        if choice == right:
            continue
        if choice in {"a", "b", "c", "d"}:
            kind = "wrong"
            yours = _option_line(item, choice)
        elif entry.get("skipped"):
            kind = "skipped"
            yours = "Skipped"
        else:
            kind = "blank"
            yours = "No answer"
        misses.append(
            {
                "number": index + 1,
                "section": _SECTION_LABEL[item["section"]],
                "prompt": item["prompt"],
                "yours": yours,
                "answer": _option_line(item, right),
                "kind": kind,
            }
        )
    return misses


def _option_line(item: dict, letter: str) -> str:
    options = item["options"]
    index = "abcd".find(letter)
    text = options[index] if 0 <= index < len(options) else ""
    return f"{letter.upper()}. {text}"


def _check_papers() -> None:
    seen: set[str] = set()
    for key, meta in _LEVELS.items():
        if len(meta["ids"]) != PAPER_SIZE:
            raise RuntimeError(f"{key} has {len(meta['ids'])} items, expected {PAPER_SIZE}")
        for item_id in meta["ids"]:
            if item_id not in BY_ID:
                raise RuntimeError(f"{key} references missing item {item_id}")
            if item_id in seen:
                raise RuntimeError(f"{item_id} is on more than one level")
            seen.add(item_id)


_check_papers()


class PlacementExam:
    """Save, finish, and publish one level path. The key never leaves."""

    def __init__(self, db: Session):
        self.db = db

    def is_placement(self, mission: Mission) -> bool:
        return (mission.content_snapshot or {}).get("mode") == "placement"

    def open_attempt(self, mission: Mission) -> PlayRun:
        """A shared code starts a fresh sitting. It does not resume someone else."""
        last_num = self.db.scalar(
            select(PlayRun.run_number)
            .where(PlayRun.mission_id == mission.id)
            .order_by(PlayRun.run_number.desc())
            .limit(1)
        )
        run = PlayRun(
            id=str(uuid.uuid4()),
            mission_id=mission.id,
            run_number=(last_num or 0) + 1,
            status=RunStatus.in_progress.value,
            score=0,
            total=0,
            souls=0,
            max_souls=0,
            cursor=0,
            placement_level=None,
            placement_answers={},
        )
        self.db.add(run)
        self.db.flush()
        return run

    def choose_level(self, run: PlayRun, level: str) -> None:
        """Lock this sitting to A1 or A2. A second, different choice is refused."""
        if run.status == RunStatus.finished.value:
            raise ValueError("finished")
        picked = (level or "").strip().lower()
        if picked not in _LEVELS:
            raise ValueError("bad_level")
        if run.placement_level and run.placement_level != picked:
            raise ValueError("level_locked")
        if run.placement_level == picked:
            return
        run.placement_level = picked
        run.total = PAPER_SIZE
        run.cursor = 0
        run.placement_answers = {}

    def open_next(self, mission: Mission, run: PlayRun) -> PlayRun:
        """After a strong A1, start a new A2 sitting on the same code."""
        if run.status != RunStatus.finished.value:
            raise ValueError("not_finished")
        if run.placement_level != "a1":
            raise ValueError("no_next")
        report = build_report(run.placement_answers or {}, run.placement_level)
        if not report["passed"]:
            raise ValueError("not_passed")
        nxt = self.open_attempt(mission)
        self.choose_level(nxt, "a2")
        return nxt

    def record(
        self,
        run: PlayRun,
        *,
        item_id: str | None,
        choice: str | None,
        skipped: bool,
        cursor: int | None,
    ) -> None:
        if run.status == RunStatus.finished.value:
            raise ValueError("finished")
        items = paper_items(run.placement_level)
        if not items:
            raise ValueError("no_level")
        if cursor is not None:
            run.cursor = max(0, min(int(cursor), len(items) - 1))
        item_id = (item_id or "").strip()
        if not item_id:
            return
        allowed = {item["id"] for item in items}
        if item_id not in allowed:
            raise ValueError("bad_item")
        letter = (choice or "").strip().lower()
        if letter:
            if letter not in {"a", "b", "c", "d"}:
                raise ValueError("bad_choice")
            entry = {"choice": letter, "skipped": False}
        elif skipped:
            entry = {"choice": None, "skipped": True}
        else:
            entry = {"choice": None, "skipped": False}
        # A new dict so SQLAlchemy notices the JSON change.
        answers = dict(run.placement_answers or {})
        answers[item_id] = entry
        run.placement_answers = answers

    def finish(self, run: PlayRun) -> None:
        if run.status == RunStatus.finished.value:
            return
        if not run.placement_level:
            raise ValueError("no_level")
        report = build_report(run.placement_answers or {}, run.placement_level)
        run.score = report["mark"]
        run.total = report["total"]
        run.status = RunStatus.finished.value
        run.finished_at = datetime.now(timezone.utc)

    def public_state(self, mission: Mission, run: PlayRun, token: str) -> dict:
        finished = run.status == RunStatus.finished.value
        level = run.placement_level
        meta = _LEVELS.get(level or "")
        items = paper_items(level)
        report = build_report(run.placement_answers or {}, level) if finished and meta else None
        passages = _passages_for(items) if items and not finished else []
        return {
            "token": token,
            "mode": "placement",
            "mission": {
                "id": mission.id,
                "focus": mission.focus,
                "theme": mission.theme,
                "unit_label": mission.unit_label,
                "student_display_name": mission.student_display_name,
            },
            "run": {
                "id": run.id,
                "status": run.status,
                "cursor": run.cursor,
            },
            "placement": {
                "intro": INTRO,
                "level": level,
                "level_code": meta["code"] if meta else None,
                "level_name": meta["name"] if meta else None,
                "pass_mark": PASS_MARK,
                "levels": level_cards(),
                "cursor": run.cursor,
                "total": len(items),
                "questions": [] if finished else [_public_question(item, index) for index, item in enumerate(items)],
                "passages": passages,
                "answers": {} if finished else _public_answers(run.placement_answers),
                "report": report,
            },
        }


def _passages_for(items: list[dict]) -> list[dict]:
    seen: list[str] = []
    for item in items:
        passage_id = item["passage_id"]
        if passage_id and passage_id not in seen:
            seen.append(passage_id)
    return [PASSAGES[passage_id] for passage_id in seen]


def _public_question(item: dict, index: int) -> dict:
    """Sitting numbers run 1…20. The printed paper number stays in the bank."""
    return {
        "id": item["id"],
        "index": index,
        "number": index + 1,
        "section": item["section"],
        "section_label": _SECTION_LABEL[item["section"]],
        "prompt": item["prompt"],
        "passage_id": item["passage_id"],
        "options": [
            {"letter": letter, "text": text}
            for letter, text in zip("abcd", item["options"], strict=True)
        ],
    }


def _public_answers(raw: dict | None) -> dict:
    out: dict[str, dict] = {}
    for item_id, entry in (raw or {}).items():
        if item_id not in BY_ID or not isinstance(entry, dict):
            continue
        choice = entry.get("choice")
        out[item_id] = {
            "choice": choice if choice in {"a", "b", "c", "d"} else None,
            "skipped": bool(entry.get("skipped")) and not choice,
        }
    return out
