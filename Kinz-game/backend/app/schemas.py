from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class MissionItemIn(BaseModel):
    id: str | None = None
    type: Literal["fill", "mcq", "match"] = "fill"
    prompt: str
    answer: Any = ""
    options: list[str] | None = None
    correct: int | None = None
    skill_tag: str | None = None


class CreateMissionRequest(BaseModel):
    focus: Literal["grammar", "vocab", "reading"]
    items: list[MissionItemIn]
    theme: str = ""
    unit_label: str = ""
    student_display_name: str = ""
    session_id: str | None = None
    student_id: str | None = None
    lesson_id: str | None = None
    curriculum: str | None = None
    max_runs: int | None = None
    # Dev/demo only — ignored unless server allows (seed uses factory directly)
    demo_code: str | None = None


class CreateMissionResponse(BaseModel):
    mission_id: str
    code: str
    play_url_path: str
    focus: str
    expires_at: str
    item_count: int


class RedeemRequest(BaseModel):
    code: str = Field(min_length=4, max_length=16)


class AnswerIn(BaseModel):
    item_id: str | None = None
    practice_item_id: int | None = None
    answer: str = ""


class SubmitRunRequest(BaseModel):
    answers: list[AnswerIn]


class AnswerEnemyRequest(BaseModel):
    item_id: str
    answer: str = ""


class SubmitPracticeRequest(BaseModel):
    answers: list[AnswerIn]


class PlacementUpdate(BaseModel):
    """One save while a placement sitting is open. Letters only — never a score."""

    item_id: str | None = None
    choice: str | None = None
    skipped: bool = False
    cursor: int | None = Field(default=None, ge=0, le=500)


class DoorTicket(BaseModel):
    """Short-lived pass minted by the teacher platform for an operations account."""

    ticket: str


class PlacementLevelChoice(BaseModel):
    """A1 or A2. One sitting keeps the level it started with."""

    level: Literal["a1", "a2"]
