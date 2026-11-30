"""Path combat: walk → fight enemies with answers → souls → revive exercise."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from jose import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import Settings
from app.models import (
    Mission,
    PlayRun,
    PracticeKind,
    PracticeSet,
    PracticeStatus,
    RunItem,
    RunStatus,
)
from app.modules.code_vault import CodeVault, RedeemErr
from app.modules.grader import grade_item
from app.modules.placement import PLACEMENT_TTL_MINUTES, PlacementExam
from app.modules.remediation import RemediationEngine, unique_misses


class PlayError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class PlayService:
    def __init__(self, db: Session, settings: Settings):
        self.db = db
        self.settings = settings
        self.codes = CodeVault(db, settings)
        self.remediation = RemediationEngine(db)
        self.placement = PlacementExam(db)

    def mint_play_token(
        self, mission_id: str, run_id: str | None = None, ttl_minutes: int | None = None
    ) -> str:
        now = datetime.now(timezone.utc)
        minutes = ttl_minutes if ttl_minutes is not None else self.settings.play_jwt_ttl_minutes
        payload = {
            "sub": mission_id,
            "run_id": run_id,
            "iat": now,
            "exp": now + timedelta(minutes=minutes),
            "typ": "play",
        }
        return jwt.encode(payload, self.settings.play_jwt_secret, algorithm="HS256")

    def decode_play_token(self, token: str) -> dict:
        try:
            data = jwt.decode(token, self.settings.play_jwt_secret, algorithms=["HS256"])
        except Exception as exc:
            raise PlayError("invalid_token", "Play session expired or invalid", 401) from exc
        if data.get("typ") != "play":
            raise PlayError("invalid_token", "Invalid play token", 401)
        return data

    def _mission(self, mission_id: str) -> Mission:
        mission = self.db.get(Mission, mission_id)
        if not mission or mission.revoked:
            raise PlayError("not_found", "Mission not available", 404)
        return mission

    def redeem(self, code: str, ip: str) -> dict:
        result = self.codes.redeem(code, ip)
        if isinstance(result, RedeemErr):
            raise PlayError(result.reason, f"Cannot redeem code: {result.reason}", 403)

        mission = result.mission
        if self.placement.is_placement(mission):
            run = self.placement.open_attempt(mission)
            self.db.commit()
            token = self.mint_play_token(mission.id, run.id, ttl_minutes=PLACEMENT_TTL_MINUTES)
            return self.placement.public_state(mission, run, token)

        in_progress = self.db.scalar(
            select(PlayRun).where(
                PlayRun.mission_id == mission.id,
                PlayRun.status.in_([RunStatus.in_progress.value, RunStatus.downed.value]),
            )
        )
        if in_progress:
            run = in_progress
        else:
            latest = self.db.scalar(
                select(PlayRun)
                .where(PlayRun.mission_id == mission.id)
                .order_by(PlayRun.run_number.desc())
                .limit(1)
            )
            if latest:
                run = latest
            else:
                run = self._start_run(mission)

        self.db.commit()
        token = self.mint_play_token(mission.id, run.id if run else None)
        return self._mission_state(mission, run, token)

    def _start_run(self, mission: Mission) -> PlayRun:
        gate = self.remediation.restart_decision(mission)
        if not gate.allowed:
            raise PlayError(gate.reason, f"Cannot start run: {gate.reason}", 409)

        last_num = self.db.scalar(
            select(PlayRun.run_number)
            .where(PlayRun.mission_id == mission.id)
            .order_by(PlayRun.run_number.desc())
            .limit(1)
        )
        run_number = (last_num or 0) + 1
        if run_number > mission.max_runs:
            raise PlayError("max_runs", "No more runs left for this mission", 409)

        items = (mission.content_snapshot or {}).get("items") or []
        run = PlayRun(
            id=str(uuid.uuid4()),
            mission_id=mission.id,
            run_number=run_number,
            status=RunStatus.in_progress.value,
            total=len(items),
            souls=3,
            max_souls=3,
            cursor=0,
            score=0,
        )
        self.db.add(run)
        self.db.flush()
        return run

    def restart(self, mission_id: str) -> dict:
        mission = self._mission(mission_id)
        if self.placement.is_placement(mission):
            raise PlayError("placement", "A placement test is a single sitting", 409)
        run = self._start_run(mission)
        self.db.commit()
        token = self.mint_play_token(mission.id, run.id)
        return self._mission_state(mission, run, token)

    def answer_enemy(self, mission_id: str, run_id: str, item_id: str, answer: str) -> dict:
        """Grade one path encounter. Correct advances; wrong costs a soul.

        The expected answer stays on the server while this enemy is still
        the one in front of the student. It is included in ``mistakes`` only
        after the path is cleared.
        """
        mission = self._mission(mission_id)
        if self.placement.is_placement(mission):
            raise PlayError("placement", "Answer this on the placement test, not the path", 409)
        run = self.db.get(PlayRun, run_id)
        if not run or run.mission_id != mission.id:
            raise PlayError("not_found", "Run not found", 404)
        if run.status == RunStatus.downed.value:
            raise PlayError("downed", "You are down — complete the revive exercise first", 409)
        if run.status == RunStatus.finished.value:
            raise PlayError("already_finished", "This path is already finished", 409)

        snap_items = (mission.content_snapshot or {}).get("items") or []
        if run.cursor < 0 or run.cursor >= len(snap_items):
            raise PlayError("bad_cursor", "No enemy at this point on the path", 400)

        current = snap_items[run.cursor]
        if str(current.get("id")) != str(item_id):
            raise PlayError("wrong_enemy", "That is not the enemy you face now", 400)

        graded = grade_item(current, answer)
        self.db.add(
            RunItem(
                run_id=run.id,
                item_id=str(current["id"]),
                prompt=current.get("prompt", ""),
                item_type=current.get("type", "fill"),
                expected=graded.expected_display,
                student_answer=answer,
                correct=graded.correct,
                skill_tag=str(current.get("skill_tag") or mission.focus),
            )
        )

        event = "hit"
        if graded.correct:
            run.score += 1
            run.cursor += 1
            event = "defeated"
            if run.cursor >= len(snap_items):
                run.status = RunStatus.finished.value
                run.finished_at = datetime.now(timezone.utc)
                pct = (run.score / run.total) if run.total else 0
                if mission.best_score is None or pct >= (mission.best_score or 0):
                    mission.best_score = pct
                    mission.best_total = run.total
                self.db.flush()
                self.db.refresh(run)
                run = self.db.scalar(
                    select(PlayRun)
                    .options(joinedload(PlayRun.items), joinedload(PlayRun.practice_sets))
                    .where(PlayRun.id == run.id)
                )
                assert run is not None
                practice = self.remediation.build_practice_for_run(run, mission)
                self.db.commit()
                token = self.mint_play_token(mission.id, run.id)
                state = self._mission_state(mission, run, token)
                state["event"] = "path_cleared"
                state["practice"] = self._practice_public(practice) if practice else None
                return state
        else:
            run.souls = max(0, run.souls - 1)
            if run.souls <= 0:
                run.status = RunStatus.downed.value
                event = "downed"
                self.db.flush()
                # Load items for revive builder
                self.db.refresh(run)
                run = self.db.scalar(
                    select(PlayRun)
                    .options(joinedload(PlayRun.items))
                    .where(PlayRun.id == run.id)
                )
                assert run is not None
                practice = self.remediation.build_revive_exercise(run, mission)
                self.db.commit()
                token = self.mint_play_token(mission.id, run.id)
                state = self._mission_state(mission, run, token)
                state["event"] = event
                state["last_result"] = {"correct": False}
                state["practice"] = self._practice_public(practice)
                return state
            event = "hit"

        self.db.commit()
        token = self.mint_play_token(mission.id, run.id)
        state = self._mission_state(mission, run, token)
        state["event"] = event
        state["last_result"] = {"correct": graded.correct}
        return state

    def submit_run(self, mission_id: str, run_id: str, answers: list[dict]) -> dict:
        """Legacy bulk submit — kept for tests; prefer answer_enemy."""
        for a in answers:
            state = self.answer_enemy(
                mission_id, run_id, str(a.get("item_id")), str(a.get("answer", ""))
            )
            if state.get("run", {}).get("status") in (
                RunStatus.finished.value,
                RunStatus.downed.value,
            ):
                return state
            # After correct, cursor moved; after hit, same cursor — stop bulk if downed
        mission = self._mission(mission_id)
        run = self.db.get(PlayRun, run_id)
        token = self.mint_play_token(mission_id, run_id)
        return self._mission_state(mission, run, token)

    def get_practice(self, mission_id: str, practice_id: str) -> dict:
        practice = self.db.scalar(
            select(PracticeSet)
            .options(joinedload(PracticeSet.items))
            .where(PracticeSet.id == practice_id, PracticeSet.mission_id == mission_id)
        )
        if not practice:
            raise PlayError("not_found", "Practice set not found", 404)
        return self._practice_public(practice)

    def submit_practice(self, mission_id: str, practice_id: str, answers: list[dict]) -> dict:
        practice = self.db.scalar(
            select(PracticeSet)
            .options(joinedload(PracticeSet.items))
            .where(PracticeSet.id == practice_id, PracticeSet.mission_id == mission_id)
        )
        if not practice:
            raise PlayError("not_found", "Practice set not found", 404)

        mission = self._mission(mission_id)
        run = self.db.get(PlayRun, practice.run_id)

        if practice.status == PracticeStatus.cleared.value:
            return {
                "cleared": True,
                "practice": self._practice_public(practice),
                "restart": self.remediation.restart_decision(mission).__dict__,
                **self._mission_state(mission, run, self.mint_play_token(mission.id, run.id if run else None)),
            }

        by_practice_id = {
            str(a.get("practice_item_id")): str(a.get("answer", ""))
            for a in answers
            if a.get("practice_item_id") is not None
        }
        by_item_id = {
            str(a.get("item_id")): str(a.get("answer", "")) for a in answers if a.get("item_id")
        }
        all_ok = True
        for pi in practice.items:
            student = by_practice_id.get(str(pi.id), by_item_id.get(pi.item_id, ""))
            fake_item = {"type": pi.item_type, "answer": pi.expected, "options": pi.options}
            graded = grade_item(fake_item, student)
            pi.student_answer = student
            pi.correct = graded.correct
            if not graded.correct:
                all_ok = False

        if all_ok and practice.items:
            self.remediation.mark_practice_cleared(practice)
            if practice.kind == PracticeKind.revive.value and run:
                # Earn one soul back; face the same enemy again
                run.souls = min(run.max_souls, max(1, run.souls + 1))
                run.status = RunStatus.in_progress.value

        self.db.commit()
        token = self.mint_play_token(mission.id, run.id if run else None)
        state = self._mission_state(mission, run, token)
        return {
            "cleared": practice.status == PracticeStatus.cleared.value,
            "practice": self._practice_public(practice),
            "restart": self.remediation.restart_decision(mission).__dict__,
            "event": "revived" if practice.kind == PracticeKind.revive.value and practice.status == PracticeStatus.cleared.value else None,
            **{k: state[k] for k in ("token", "mission", "run", "items", "enemy", "path")},
        }

    def choose_placement_level(self, mission_id: str, run_id: str, level: str) -> dict:
        mission, run = self._placement_run(mission_id, run_id)
        try:
            self.placement.choose_level(run, level)
        except ValueError as exc:
            self._placement_value_error(exc)
        self.db.commit()
        token = self.mint_play_token(mission.id, run.id, ttl_minutes=PLACEMENT_TTL_MINUTES)
        return self.placement.public_state(mission, run, token)

    def continue_placement(self, mission_id: str, run_id: str) -> dict:
        """Open A2 after a strong A1. The new sitting gets a new token."""
        mission, run = self._placement_run(mission_id, run_id)
        try:
            nxt = self.placement.open_next(mission, run)
        except ValueError as exc:
            self._placement_value_error(exc)
        self.db.commit()
        token = self.mint_play_token(mission.id, nxt.id, ttl_minutes=PLACEMENT_TTL_MINUTES)
        return self.placement.public_state(mission, nxt, token)

    def save_placement(
        self,
        mission_id: str,
        run_id: str,
        *,
        item_id: str | None,
        choice: str | None,
        skipped: bool,
        cursor: int | None,
    ) -> dict:
        mission, run = self._placement_run(mission_id, run_id)
        try:
            self.placement.record(
                run, item_id=item_id, choice=choice, skipped=skipped, cursor=cursor
            )
        except ValueError as exc:
            self._placement_value_error(exc)
        self.db.commit()
        token = self.mint_play_token(mission.id, run.id, ttl_minutes=PLACEMENT_TTL_MINUTES)
        return self.placement.public_state(mission, run, token)

    def finish_placement(self, mission_id: str, run_id: str) -> dict:
        mission, run = self._placement_run(mission_id, run_id)
        try:
            self.placement.finish(run)
        except ValueError as exc:
            self._placement_value_error(exc)
        self.db.commit()
        token = self.mint_play_token(mission.id, run.id, ttl_minutes=PLACEMENT_TTL_MINUTES)
        return self.placement.public_state(mission, run, token)

    def _placement_run(self, mission_id: str, run_id: str) -> tuple[Mission, PlayRun]:
        mission = self._mission(mission_id)
        if not self.placement.is_placement(mission):
            raise PlayError("not_placement", "This code is not a placement test", 409)
        run = self.db.get(PlayRun, run_id)
        if not run or run.mission_id != mission.id:
            raise PlayError("not_found", "Test attempt not found", 404)
        return mission, run

    def _placement_value_error(self, exc: ValueError) -> None:
        code = str(exc)
        messages = {
            "finished": (409, "This test is already finished"),
            "bad_choice": (400, "Choose a, b, c, or d"),
            "bad_item": (400, "That question is not on this test"),
            "bad_level": (400, "Choose A1 or A2"),
            "level_locked": (409, "This sitting already has a level"),
            "no_level": (409, "Choose A1 or A2 before answering"),
            "not_finished": (409, "Finish A1 before opening A2"),
            "no_next": (409, "A2 does not open another level"),
            "not_passed": (409, "A2 opens after a strong A1 mark"),
        }
        status, message = messages.get(code, (400, "That question is not on this test"))
        raise PlayError(code if code in messages else "bad_item", message, status) from exc

    def state(self, mission_id: str, run_id: str | None = None) -> dict:
        mission = self._mission(mission_id)
        if self.placement.is_placement(mission):
            if not run_id:
                raise PlayError("no_run", "No test attempt on this session", 400)
            run = self.db.get(PlayRun, run_id)
            if not run or run.mission_id != mission.id:
                raise PlayError("not_found", "Test attempt not found", 404)
            token = self.mint_play_token(mission.id, run.id, ttl_minutes=PLACEMENT_TTL_MINUTES)
            return self.placement.public_state(mission, run, token)
        run = self.db.scalar(
            select(PlayRun)
            .options(joinedload(PlayRun.items), joinedload(PlayRun.practice_sets))
            .where(PlayRun.mission_id == mission.id)
            .order_by(PlayRun.run_number.desc())
            .limit(1)
        )
        token = self.mint_play_token(mission.id, run.id if run else None)
        return self._mission_state(mission, run, token)

    def _practice_public(self, practice: PracticeSet | None) -> dict | None:
        if not practice:
            return None
        items = practice.items or []
        return {
            "id": practice.id,
            "kind": practice.kind,
            "status": practice.status,
            "items": [
                {
                    "practice_item_id": pi.id,
                    "item_id": pi.item_id,
                    "prompt": pi.prompt,
                    "type": pi.item_type,
                    "options": pi.options,
                    "skill_tag": pi.skill_tag,
                    "source": pi.source,
                    "correct": pi.correct
                    if practice.status == PracticeStatus.cleared.value
                    else None,
                }
                for pi in items
            ],
        }

    def _public_item(self, it: dict) -> dict:
        return {
            "id": it["id"],
            "type": it.get("type", "fill"),
            "prompt": it.get("prompt", ""),
            "options": it.get("options"),
            "skill_tag": it.get("skill_tag"),
        }

    def _mission_state(self, mission: Mission, run: PlayRun | None, token: str) -> dict:
        snap = mission.content_snapshot or {}
        items = snap.get("items") or []
        gate = self.remediation.restart_decision(mission)

        practice = None
        if run:
            practice = self.remediation.open_practice(run.id)
            if practice and not practice.items:
                practice = self.db.scalar(
                    select(PracticeSet)
                    .options(joinedload(PracticeSet.items))
                    .where(PracticeSet.id == practice.id)
                )

        enemy = None
        if run and run.status == RunStatus.in_progress.value and 0 <= run.cursor < len(items):
            enemy = self._public_item(items[run.cursor])

        return {
            "token": token,
            "mission": {
                "id": mission.id,
                "focus": mission.focus,
                "theme": mission.theme,
                "unit_label": mission.unit_label,
                "student_display_name": mission.student_display_name,
                "best_score": mission.best_score,
                "expires_at": mission.expires_at.isoformat(),
                "max_runs": mission.max_runs,
            },
            "run": None
            if not run
            else {
                "id": run.id,
                "run_number": run.run_number,
                "status": run.status,
                "score": run.score,
                "total": run.total,
                "souls": run.souls,
                "max_souls": run.max_souls,
                "cursor": run.cursor,
            },
            "path": {
                "length": len(items),
                "position": run.cursor if run else 0,
            },
            "enemy": enemy,
            # Full list only when needed for legacy clients
            "items": [self._public_item(it) for it in items]
            if run and run.status == RunStatus.in_progress.value
            else [],
            "restart": gate.__dict__,
            "practice": self._practice_public(practice),
            # The key for a miss is part of a finished run only. An open fight
            # must not learn the answer from this list.
            "mistakes": self._finished_mistakes(run),
        }

    def _finished_mistakes(self, run: PlayRun | None) -> list[dict]:
        if not run or run.status != RunStatus.finished.value:
            return []
        return [
            {
                "item_id": ri.item_id,
                "prompt": ri.prompt,
                "student_answer": ri.student_answer,
                "expected": ri.expected,
                "skill_tag": ri.skill_tag,
            }
            for ri in unique_misses(run.items or [])
        ]
