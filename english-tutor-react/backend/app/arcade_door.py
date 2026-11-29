"""Mint the short-lived pass an operations account uses to open Kinz Arcade.

The arcade checks these claims with the same secret. Keep the claim names
in step with Kinz-game/backend/app/modules/door.py.
"""

from datetime import UTC, datetime, timedelta

from jose import jwt

DOOR_AUDIENCE = "kinz-arcade"
TICKET_MINUTES = 10


def mint_operations_ticket(profile_id: str, secret: str) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": profile_id,
            "typ": "arcade-door",
            "aud": DOOR_AUDIENCE,
            "role": "operations",
            "iat": now,
            "exp": now + timedelta(minutes=TICKET_MINUTES),
        },
        secret,
        algorithm="HS256",
    )
