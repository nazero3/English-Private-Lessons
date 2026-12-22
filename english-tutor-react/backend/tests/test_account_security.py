"""Sign-in limits, the PIN rule, and demo account cleanup. Database checks roll back."""

import unittest
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.accounts import (
    create_manager,
    disable_demo_passwords,
    find_demo_accounts,
    remove_unused_demo_accounts,
)
from app.auth import hash_password, verify_password
from app.database import SessionLocal
from app.deps import require_family_editor
from app.login_guard import MAX_PER_ACCOUNT, MAX_PER_ADDRESS, WINDOW_SECONDS, LoginGuard, client_address
from app.models import AppRole, LessonSession, Profile, User
from app.pin import checked_pin


def visitor(address, peer="172.18.0.3"):
    return SimpleNamespace(client=SimpleNamespace(host=peer), headers={"x-forwarded-for": address})


class LoginGuardTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.guard = LoginGuard(clock=lambda: self.now)

    def fail(self, address, times):
        for _ in range(times):
            self.guard.record_failure("a@b.c", visitor(address))

    def blocked(self, address, account="a@b.c"):
        try:
            self.guard.refuse_if_blocked(account, visitor(address))
        except HTTPException as exc:
            self.assertEqual(exc.status_code, 429)
            return True
        return False

    def test_blocks_one_address_without_locking_out_the_others(self):
        self.fail("8.8.8.8", MAX_PER_ADDRESS - 1)
        self.assertFalse(self.blocked("8.8.8.8"))
        self.fail("8.8.8.8", 1)
        self.assertTrue(self.blocked("8.8.8.8"))
        self.assertFalse(self.blocked("1.1.1.1"))
        self.assertFalse(self.blocked("8.8.8.8", account="other@b.c"))

    def test_changing_address_does_not_buy_unlimited_guesses(self):
        for n in range(MAX_PER_ACCOUNT):
            self.fail(f"8.8.4.{n}", 1)
        self.assertTrue(self.blocked("1.1.1.1"))

    def test_opens_again_after_the_window(self):
        self.fail("8.8.8.8", MAX_PER_ADDRESS)
        self.now += WINDOW_SECONDS + 1
        self.assertFalse(self.blocked("8.8.8.8"))

    def test_success_clears_the_address(self):
        self.fail("8.8.8.8", MAX_PER_ADDRESS - 1)
        self.guard.record_success("a@b.c", visitor("8.8.8.8"))
        self.fail("8.8.8.8", MAX_PER_ADDRESS - 1)
        self.assertFalse(self.blocked("8.8.8.8"))


class ClientAddressTests(unittest.TestCase):
    def test_reads_the_visitor_behind_both_proxies(self):
        self.assertEqual(client_address(visitor("8.8.8.8, 172.18.0.5")), "8.8.8.8")

    def test_ignores_an_address_the_caller_invented(self):
        self.assertEqual(client_address(visitor("1.1.1.1, 8.8.8.8, 172.18.0.5")), "8.8.8.8")
        self.assertEqual(client_address(visitor("1.1.1.1", peer="8.8.8.8")), "8.8.8.8")


class PinTests(unittest.TestCase):
    def test_refuses_guessable_pins(self):
        for pin in ("123456", "654321", "000000", "121212", "4821", "12ab56", "٤٨٢٩١٧"):
            with self.subTest(pin), self.assertRaises(ValueError):
                checked_pin(pin)

    def test_accepts_an_ordinary_pin(self):
        self.assertEqual(checked_pin(" 48291734 "), "48291734")


class FamilyEditorTests(unittest.TestCase):
    def test_operations_and_manager_can_manage_pins(self):
        for role in (AppRole.operations, AppRole.manager):
            with self.subTest(role):
                profile = SimpleNamespace(role=role)
                self.assertIs(require_family_editor(profile), profile)

    def test_teacher_and_parent_cannot_manage_pins(self):
        for role in (AppRole.teacher, AppRole.parent):
            with self.subTest(role), self.assertRaises(HTTPException) as caught:
                require_family_editor(SimpleNamespace(role=role))
            self.assertEqual(caught.exception.status_code, 403)


class DemoAccountTests(unittest.TestCase):
    TEACHER = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
    MANAGER = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")

    def setUp(self):
        self.db = SessionLocal()
        self.addCleanup(self.db.close)
        try:
            self.db.execute(text("SELECT 1"))
        except OperationalError:
            self.skipTest("Local Postgres is not available")
        # Local demo rows step aside. The rollback puts them back.
        self.addCleanup(self.db.rollback)
        for account in find_demo_accounts(self.db):
            self.db.query(User).filter(User.id == account.user_id).delete(synchronize_session=False)
        self.db.expire_all()

    def add(self, user_id, role, password="changeme"):
        self.db.add(User(id=user_id, email=f"{uuid4()}@example.com", password_hash=hash_password(password)))
        self.db.flush()
        self.db.add(Profile(id=user_id, full_name="Demo", role=role))
        self.db.flush()

    def test_removes_an_unused_account(self):
        self.add(self.TEACHER, AppRole.teacher)
        self.assertEqual(len(remove_unused_demo_accounts(self.db)), 1)
        self.assertEqual(find_demo_accounts(self.db), [])

    def test_keeps_an_account_that_holds_lesson_hours(self):
        self.add(self.TEACHER, AppRole.teacher)
        self.db.add(
            LessonSession(teacher_id=self.TEACHER, student_name="Sara", hours=2, session_date=datetime.now(UTC))
        )
        self.db.flush()
        self.assertEqual(remove_unused_demo_accounts(self.db), [])
        self.assertIn("hours", find_demo_accounts(self.db)[0].keep_reason)

    def test_disables_a_public_password_without_deleting_lesson_hours(self):
        self.add(self.TEACHER, AppRole.teacher)
        self.db.add(
            LessonSession(teacher_id=self.TEACHER, student_name="Sara", hours=2, session_date=datetime.now(UTC))
        )
        self.db.flush()
        self.assertEqual(len(disable_demo_passwords(self.db)), 1)
        user = self.db.get(User, self.TEACHER)
        self.assertFalse(verify_password("changeme", user.password_hash))
        self.assertEqual(self.db.query(LessonSession).filter(LessonSession.teacher_id == self.TEACHER).count(), 1)

    def test_keeps_an_adopted_account(self):
        self.add(self.TEACHER, AppRole.teacher, password="a private password")
        self.assertEqual(remove_unused_demo_accounts(self.db), [])

    def test_never_removes_the_last_manager(self):
        self.db.query(Profile).filter(Profile.role == AppRole.manager).update({"role": AppRole.teacher})
        self.add(self.MANAGER, AppRole.manager)
        self.assertEqual(remove_unused_demo_accounts(self.db), [])
        create_manager(self.db, "Owner@Example.com", "Owner", "a long password")
        self.assertEqual(len(remove_unused_demo_accounts(self.db)), 1)


if __name__ == "__main__":
    unittest.main()
