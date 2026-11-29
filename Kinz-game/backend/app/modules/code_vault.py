"""Issue, hash, and redeem human access codes. Rate-limits failed redeems."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import string
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import AccessCode, Mission, RedeemFailure

# Avoid ambiguous glyphs (0/O, 1/I/L)
_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


@dataclass(frozen=True)
class IssuedCode:
    plaintext: str
    code_hash: str
    code_hint: str


@dataclass(frozen=True)
class RedeemOk:
    mission: Mission


@dataclass(frozen=True)
class RedeemErr:
    reason: str  # invalid | expired | revoked | rate_limited | not_found


def _hash_code(code: str, secret: str) -> str:
    normalized = code.strip().upper()
    return hmac.new(secret.encode(), normalized.encode(), hashlib.sha256).hexdigest()


def generate_code(length: int = 7) -> IssuedCode:
    plaintext = "".join(secrets.choice(_ALPHABET) for _ in range(length))
    # Hash uses settings at issue time via issue_for_mission
    return IssuedCode(plaintext=plaintext, code_hash="", code_hint=plaintext[-2:])


class CodeVault:
    """Deep module: callers pass a mission + plaintext desire; vault owns hashing and limits."""

    def __init__(self, db: Session, settings: Settings):
        self.db = db
        self.settings = settings

    def issue_for_mission(self, mission: Mission, plaintext: str | None = None) -> str:
        issued = generate_code() if not plaintext else IssuedCode(
            plaintext=plaintext.strip().upper(),
            code_hash="",
            code_hint=plaintext.strip().upper()[-2:],
        )
        code_hash = _hash_code(issued.plaintext, self.settings.play_jwt_secret)
        row = AccessCode(
            mission_id=mission.id,
            code_hash=code_hash,
            code_hint=issued.plaintext[-2:],
        )
        self.db.add(row)
        self.db.flush()
        return issued.plaintext

    def _rate_limited(self, ip: str) -> bool:
        """Per address, then a higher ceiling for the whole arcade.

        The per-address count is what locks a student. The global count
        stops a flood of distinct addresses. One address cannot reach the
        global ceiling on its own, because it is already stopped at the
        lower limit.
        """
        since = datetime.now(timezone.utc) - timedelta(
            seconds=self.settings.redeem_fail_window_seconds
        )
        per_address = self.db.scalar(
            select(func.count()).select_from(RedeemFailure).where(
                RedeemFailure.ip == ip,
                RedeemFailure.created_at >= since,
            )
        )
        if (per_address or 0) >= self.settings.redeem_fail_limit:
            return True
        total = self.db.scalar(
            select(func.count())
            .select_from(RedeemFailure)
            .where(RedeemFailure.created_at >= since)
        )
        return (total or 0) >= self.settings.redeem_fail_global_limit

    def _record_failure(self, ip: str, code: str) -> None:
        self.db.add(
            RedeemFailure(ip=ip or "unknown", code_prefix=(code or "")[:4].upper())
        )
        self.db.flush()

    def redeem(self, plaintext: str, ip: str) -> RedeemOk | RedeemErr:
        if self._rate_limited(ip):
            return RedeemErr(reason="rate_limited")

        code_hash = _hash_code(plaintext, self.settings.play_jwt_secret)
        access = self.db.scalar(select(AccessCode).where(AccessCode.code_hash == code_hash))
        if not access:
            self._record_failure(ip, plaintext)
            return RedeemErr(reason="not_found")

        mission = self.db.get(Mission, access.mission_id)
        if not mission:
            self._record_failure(ip, plaintext)
            return RedeemErr(reason="not_found")
        if mission.revoked:
            return RedeemErr(reason="revoked")

        now = datetime.now(timezone.utc)
        expires = mission.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires < now:
            return RedeemErr(reason="expired")

        return RedeemOk(mission=mission)
