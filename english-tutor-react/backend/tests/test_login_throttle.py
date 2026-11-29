"""Sign-in attempts stop after repeated failures, without a database."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException

from app.client_address import client_address
from app.config import Settings
from app.login_throttle import LoginThrottle, login_throttle
from app.models import AppRole
from app.routers.auth import login, parent_login
from app.schemas import LoginRequest, ParentLoginRequest


class _Request:
    def __init__(self, host, headers=None):
        self.client = SimpleNamespace(host=host)
        self.headers = {key.lower(): value for key, value in (headers or {}).items()}


class _Query:
    def __init__(self, row):
        self.row = row

    def filter(self, *_args, **_kwargs):
        return self

    def first(self):
        return self.row


class _DB:
    def __init__(self, row):
        self.row = row

    def query(self, _model):
        return _Query(self.row)


def _profile():
    return SimpleNamespace(
        id=uuid4(),
        full_name="Teacher",
        role=AppRole.teacher,
        user=SimpleNamespace(email="teacher@example.com", phone=None, family_code=None),
        can_access_private_lessons=False,
        can_access_math_grade9=False,
        can_access_math_grade12=False,
        can_access_physics_grade12=False,
        created_at=None,
    )


class ClientAddressTests(unittest.TestCase):
    def test_real_ip_is_honored_only_from_a_private_proxy(self):
        proxied = _Request("172.18.0.4", {"x-real-ip": "203.0.113.8"})
        self.assertEqual(client_address(proxied), "203.0.113.8")

        direct = _Request("203.0.113.9", {"x-real-ip": "198.51.100.1"})
        self.assertEqual(client_address(direct), "203.0.113.9")

        missing = _Request("127.0.0.1", {})
        self.assertEqual(client_address(missing), "127.0.0.1")


class LoginThrottleTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_000.0
        self.gate = LoginThrottle(
            account_limit=5,
            address_limit=10,
            window_seconds=100,
            clock=lambda: self.now,
        )

    def test_five_failures_then_the_account_is_blocked(self):
        for _ in range(5):
            self.assertIsNone(self.gate.retry_after("teacher@example.com", "203.0.113.9"))
            self.gate.record_failure("teacher@example.com", "203.0.113.9")
        self.assertIsNotNone(self.gate.retry_after("teacher@example.com", "203.0.113.9"))

    def test_another_address_does_not_reset_the_account(self):
        for _ in range(5):
            self.gate.record_failure("teacher@example.com", "203.0.113.9")
        self.assertIsNotNone(self.gate.retry_after("teacher@example.com", "203.0.113.10"))

    def test_another_account_is_not_blocked_by_one_account(self):
        for _ in range(5):
            self.gate.record_failure("teacher@example.com", "203.0.113.9")
        self.assertIsNone(self.gate.retry_after("other@example.com", "198.51.100.4"))

    def test_success_clears_the_account_and_leaves_the_address(self):
        gate = LoginThrottle(
            account_limit=5,
            address_limit=3,
            window_seconds=100,
            clock=lambda: self.now,
        )
        for _ in range(3):
            gate.record_failure("teacher@example.com", "203.0.113.9")
        gate.record_success("teacher@example.com")
        self.assertIsNone(gate.retry_after("teacher@example.com", "198.51.100.4"))
        self.assertIsNotNone(gate.retry_after("other@example.com", "203.0.113.9"))

    def test_old_failures_expire(self):
        for _ in range(5):
            self.gate.record_failure("teacher@example.com", "203.0.113.9")
        self.now += 101
        self.assertIsNone(self.gate.retry_after("teacher@example.com", "203.0.113.9"))


class LoginRouteTests(unittest.TestCase):
    def setUp(self):
        login_throttle.reset()

    def tearDown(self):
        login_throttle.reset()

    def test_staff_login_locks_after_five_failures_and_a_success_clears_it(self):
        body = LoginRequest(email="Teacher@Example.com", password="nope")
        request = _Request("203.0.113.9")
        with patch("app.routers.auth.authenticate_user", return_value=None):
            for _ in range(5):
                with self.assertRaises(HTTPException) as caught:
                    login(body, request, db=None)
                self.assertEqual(caught.exception.status_code, 401)
            with self.assertRaises(HTTPException) as caught:
                login(body, request, db=None)
            self.assertEqual(caught.exception.status_code, 429)
            self.assertIn("Retry-After", caught.exception.headers)

        login_throttle.reset()
        with patch("app.routers.auth.authenticate_user", return_value=None):
            for _ in range(4):
                with self.assertRaises(HTTPException) as caught:
                    login(body, request, db=None)
                self.assertEqual(caught.exception.status_code, 401)
        user = SimpleNamespace(id=uuid4(), email="teacher@example.com", phone=None)
        with patch("app.routers.auth.authenticate_user", return_value=user):
            token = login(body, request, db=_DB(_profile()))
        self.assertTrue(token.access_token)
        with patch("app.routers.auth.authenticate_user", return_value=None):
            with self.assertRaises(HTTPException) as caught:
                login(body, request, db=None)
            self.assertEqual(caught.exception.status_code, 401)

    def test_a_bad_phone_does_not_count_and_five_pins_lock_the_number(self):
        request = _Request("203.0.113.20")
        with self.assertRaises(HTTPException) as caught:
            parent_login(ParentLoginRequest(phone="123", pin="0000"), request, db=None)
        self.assertEqual(caught.exception.status_code, 400)

        body = ParentLoginRequest(phone="0993000001", pin="0000")
        with patch("app.routers.auth.authenticate_parent", return_value=None):
            for _ in range(5):
                with self.assertRaises(HTTPException) as caught:
                    parent_login(body, request, db=None)
                self.assertEqual(caught.exception.status_code, 401)
            with self.assertRaises(HTTPException) as caught:
                parent_login(body, request, db=None)
            self.assertEqual(caught.exception.status_code, 429)

    def test_demo_accounts_stay_off_unless_asked(self):
        self.assertIs(Settings.model_fields["seed_demo_users"].default, False)


if __name__ == "__main__":
    unittest.main()
