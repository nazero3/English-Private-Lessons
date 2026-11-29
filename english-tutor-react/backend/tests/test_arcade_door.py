"""The operations ticket is the only pass the arcade will accept."""

import unittest
from datetime import UTC, datetime, timedelta

from jose import jwt

from app.arcade_door import DOOR_AUDIENCE, mint_operations_ticket


class ArcadeDoorTests(unittest.TestCase):
    def test_ticket_is_an_operations_pass(self):
        token = mint_operations_ticket("ops-1", "secret")
        payload = jwt.decode(token, "secret", algorithms=["HS256"], audience=DOOR_AUDIENCE)
        self.assertEqual(payload["sub"], "ops-1")
        self.assertEqual(payload["role"], "operations")
        self.assertEqual(payload["typ"], "arcade-door")
        self.assertLess(payload["exp"], (datetime.now(UTC) + timedelta(minutes=11)).timestamp())
