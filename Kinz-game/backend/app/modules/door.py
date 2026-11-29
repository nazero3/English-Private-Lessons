"""Operations door. The teacher platform mints the ticket; this module checks it.

A ticket is a short-lived pass from an operations account. Exchanging it
returns a desk token that must ride on later play calls when the door is
required. The signing secret is shared with the teacher API and never sent
to the browser as a secret.

Ticket claims: typ=arcade-door, aud=kinz-arcade, role=operations, exp in minutes.
Desk claims: typ=arcade-desk, aud=kinz-arcade, role=operations, exp in hours.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

DOOR_AUDIENCE = "kinz-arcade"
TICKET_TYPE = "arcade-door"
DESK_TYPE = "arcade-desk"
DESK_HOURS = 12


def verify_ticket(token: str, secret: str) -> str:
    """Return the operations profile id, or raise ValueError."""
    payload = _decode(token, secret, TICKET_TYPE)
    return str(payload["sub"])


def mint_desk(profile_id: str, secret: str) -> str:
    """Desk session after a ticket is accepted."""
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": profile_id,
            "typ": DESK_TYPE,
            "aud": DOOR_AUDIENCE,
            "role": "operations",
            "iat": now,
            "exp": now + timedelta(hours=DESK_HOURS),
        },
        secret,
        algorithm="HS256",
    )


def verify_desk(token: str, secret: str) -> str:
    """Return the profile id for a desk token, or raise ValueError."""
    payload = _decode(token, secret, DESK_TYPE)
    return str(payload["sub"])


def _decode(token: str, secret: str, expected_type: str) -> dict:
    if not secret or not token:
        raise ValueError("door")
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            audience=DOOR_AUDIENCE,
        )
    except JWTError as exc:
        raise ValueError("door") from exc
    if payload.get("typ") != expected_type or payload.get("role") != "operations":
        raise ValueError("door")
    if not payload.get("sub"):
        raise ValueError("door")
    return payload
