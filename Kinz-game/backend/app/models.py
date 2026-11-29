"""Persistence for missions, codes, runs, and practice sets."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.database import Base

# SQLite-friendly JSON; Postgres still accepts JSON/JSONB via SQLAlchemy JSON
JsonType = JSON().with_variant(JSONB(), "postgresql")


class MissionFocus(str, enum.Enum):
    grammar = "grammar"
    vocab = "vocab"
    reading = "reading"


class RunStatus(str, enum.Enum):
    in_progress = "in_progress"
    downed = "downed"  # 0 souls — must clear a revive exercise
    finished = "finished"


class PracticeStatus(str, enum.Enum):
    open = "open"
    cleared = "cleared"


class PracticeKind(str, enum.Enum):
    revive = "revive"  # mid-path: earn one soul back
    post_run = "post_run"  # after finishing: unlock full restart


class Mission(Base):
    __tablename__ = "missions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    focus: Mapped[str] = mapped_column(String(32), nullable=False)
    theme: Mapped[str] = mapped_column(String(255), default="")
    unit_label: Mapped[str] = mapped_column(String(128), default="")
    student_display_name: Mapped[str] = mapped_column(String(255), default="")
    # Teacher-platform refs (opaque to the player)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    student_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    lesson_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    curriculum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    content_snapshot: Mapped[dict] = mapped_column(JsonType, nullable=False, default=dict)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    max_runs: Mapped[int] = mapped_column(Integer, default=5)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    best_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    best_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    access_code: Mapped["AccessCode"] = relationship(back_populates="mission", uselist=False)
    runs: Mapped[list["PlayRun"]] = relationship(back_populates="mission")


class AccessCode(Base):
    __tablename__ = "access_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mission_id: Mapped[str] = mapped_column(ForeignKey("missions.id"), unique=True, nullable=False)
    code_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    code_hint: Mapped[str] = mapped_column(String(8), default="")  # last 2 for teacher UI
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    mission: Mapped[Mission] = relationship(back_populates="access_code")


class RedeemFailure(Base):
    """Sliding-window brute-force tracking keyed by IP + normalized code attempt."""

    __tablename__ = "redeem_failures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ip: Mapped[str] = mapped_column(String(64), index=True)
    code_prefix: Mapped[str] = mapped_column(String(16), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PlayRun(Base):
    __tablename__ = "play_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    mission_id: Mapped[str] = mapped_column(ForeignKey("missions.id"), nullable=False, index=True)
    run_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default=RunStatus.in_progress.value)
    score: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    # Path combat: each wrong answer costs a soul; 0 → downed until revive exercise
    souls: Mapped[int] = mapped_column(Integer, default=3)
    max_souls: Mapped[int] = mapped_column(Integer, default=3)
    cursor: Mapped[int] = mapped_column(Integer, default=0)  # current enemy index, or placement question
    # Placement sittings only. Empty until the student picks a1 or a2.
    placement_level: Mapped[str | None] = mapped_column(String(8), nullable=True)
    # Placement sittings only: {item_id: {choice, skipped}}. Arcade runs leave this empty.
    placement_answers: Mapped[dict | None] = mapped_column(JsonType, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    mission: Mapped[Mission] = relationship(back_populates="runs")
    items: Mapped[list["RunItem"]] = relationship(back_populates="run", cascade="all, delete-orphan")
    practice_sets: Mapped[list["PracticeSet"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )

    __table_args__ = (UniqueConstraint("mission_id", "run_number", name="uq_mission_run_number"),)


class RunItem(Base):
    __tablename__ = "run_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("play_runs.id"), nullable=False, index=True)
    item_id: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, default="")
    item_type: Mapped[str] = mapped_column(String(32), default="fill")
    expected: Mapped[str] = mapped_column(Text, default="")
    student_answer: Mapped[str] = mapped_column(Text, default="")
    correct: Mapped[bool] = mapped_column(Boolean, default=False)
    skill_tag: Mapped[str] = mapped_column(String(64), default="")

    run: Mapped[PlayRun] = relationship(back_populates="items")


class PracticeSet(Base):
    __tablename__ = "practice_sets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("play_runs.id"), nullable=False, index=True)
    mission_id: Mapped[str] = mapped_column(ForeignKey("missions.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(32), default=PracticeKind.revive.value)
    status: Mapped[str] = mapped_column(String(32), default=PracticeStatus.open.value)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    cleared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[PlayRun] = relationship(back_populates="practice_sets")
    items: Mapped[list["PracticeItem"]] = relationship(
        back_populates="practice_set", cascade="all, delete-orphan"
    )


class PracticeItem(Base):
    __tablename__ = "practice_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    practice_set_id: Mapped[str] = mapped_column(ForeignKey("practice_sets.id"), nullable=False, index=True)
    item_id: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, default="")
    item_type: Mapped[str] = mapped_column(String(32), default="fill")
    options: Mapped[list | None] = mapped_column(JsonType, nullable=True)
    expected: Mapped[str] = mapped_column(Text, default="")
    skill_tag: Mapped[str] = mapped_column(String(64), default="")
    source: Mapped[str] = mapped_column(String(32), default="missed")  # missed | variant
    student_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    practice_set: Mapped[PracticeSet] = relationship(back_populates="items")
