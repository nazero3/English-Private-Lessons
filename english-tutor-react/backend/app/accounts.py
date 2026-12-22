"""Server commands for accounts that no screen can create or clean up.

    python -m app.accounts create-manager --email you@example.com --name "Your Name"
    python -m app.accounts demo            # list leftover demo accounts, change nothing
    python -m app.accounts demo --remove   # delete unused ones; disable public passwords on the rest

Older versions installed demo accounts whose passwords are in the public
repository. Deleting a teacher also deletes that teacher's lesson hours, so
an account that somebody adopted (new password) or that holds real lessons
is reported and kept. Cleanup replaces any remaining public password with a
random one, so no published credential can open an account.
"""

from __future__ import annotations

import argparse
import getpass
import secrets
import sys
from dataclasses import dataclass
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from .auth import hash_password, verify_password
from .database import SessionLocal
from .models import AppRole, LessonSession, Profile, Student, User

MIN_PASSWORD = 12

# id -> password published in the repository
_DEMO_USERS = {
    UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"): "changeme",  # manager
    UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"): "changeme",  # teacher
    UUID("cccccccc-cccc-cccc-cccc-cccccccccccc"): "changeme",  # student
    UUID("eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"): "123456",  # parent
    UUID("ffffffff-ffff-ffff-ffff-ffffffffffff"): "changeme",  # operations
}
_DEMO_STUDENT = UUID("dddddddd-dddd-dddd-dddd-dddddddddddd")


@dataclass(frozen=True)
class DemoAccount:
    user_id: UUID
    label: str
    published_password: bool
    keep_reason: str  # empty when it is safe to delete


def find_demo_accounts(db: Session) -> list[DemoAccount]:
    found = []
    for user_id, password in _DEMO_USERS.items():
        user = db.get(User, user_id)
        if not user:
            continue
        profile = db.get(Profile, user_id)
        published = verify_password(password, user.password_hash)
        found.append(
            DemoAccount(
                user_id=user_id,
                label=f"{profile.role.value if profile else 'no profile'}: {user.email or user.phone}",
                published_password=published,
                keep_reason=_keep_reason(db, user_id, profile, published),
            )
        )
    return found


def _keep_reason(db: Session, user_id: UUID, profile: Profile | None, published: bool) -> str:
    if not published:
        return "its password was changed, so somebody uses it"
    lessons = db.query(LessonSession).filter(LessonSession.teacher_id == user_id).count()
    if lessons:
        return f"it holds {lessons} lesson(s), and deleting it would delete their hours"
    students = db.query(Student).filter(Student.teacher_id == user_id, Student.id != _DEMO_STUDENT).count()
    if students:
        return f"it has {students} student(s)"
    if profile and profile.role == AppRole.manager:
        others = db.query(Profile).filter(Profile.role == AppRole.manager, Profile.id != user_id).count()
        if not others:
            return "it is the only manager. Run create-manager first"
    return ""


def remove_unused_demo_accounts(db: Session) -> list[DemoAccount]:
    """Delete what is safe to delete. Returns the accounts that were removed."""
    removed = [account for account in find_demo_accounts(db) if not account.keep_reason]
    for account in removed:
        # Bulk delete: the database cascades, the ORM would first null the keys.
        db.query(User).filter(User.id == account.user_id).delete(synchronize_session=False)
    db.flush()
    db.expire_all()
    student = db.get(Student, _DEMO_STUDENT)
    if (
        student
        and student.full_name == "Demo Student"
        and not db.query(LessonSession).filter(LessonSession.student_id == _DEMO_STUDENT).count()
    ):
        db.query(Student).filter(Student.id == _DEMO_STUDENT).delete(synchronize_session=False)
    return removed


def disable_demo_passwords(db: Session) -> list[DemoAccount]:
    disabled = [account for account in find_demo_accounts(db) if account.published_password]
    for account in disabled:
        user = db.get(User, account.user_id)
        user.password_hash = hash_password(secrets.token_urlsafe(32))
    db.flush()
    return disabled


def create_manager(db: Session, email: str, name: str, password: str) -> UUID:
    email = email.lower().strip()
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"The password needs at least {MIN_PASSWORD} characters.")
    if db.query(User).filter(User.email == email).first():
        raise ValueError("An account with this email already exists.")
    user_id = uuid4()
    db.add(User(id=user_id, email=email, password_hash=hash_password(password)))
    db.add(
        Profile(
            id=user_id,
            full_name=name.strip() or "Manager",
            role=AppRole.manager,
            can_access_private_lessons=True,
            can_access_math_grade9=True,
            can_access_math_grade12=True,
            can_access_physics_grade12=True,
        )
    )
    db.flush()
    return user_id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.accounts")
    commands = parser.add_subparsers(dest="command", required=True)
    manager = commands.add_parser("create-manager")
    manager.add_argument("--email", required=True)
    manager.add_argument("--name", default="Manager")
    demo = commands.add_parser("demo")
    demo.add_argument("--remove", action="store_true")
    args = parser.parse_args(argv)

    with SessionLocal() as db:
        if args.command == "create-manager":
            # Prompted, so the password does not land in the shell history.
            password = getpass.getpass("New manager password: ")
            if password != getpass.getpass("Again: "):
                print("The passwords do not match.", file=sys.stderr)
                return 1
            try:
                create_manager(db, args.email, args.name, password)
            except ValueError as exc:
                print(exc, file=sys.stderr)
                return 1
            db.commit()
            print(f"Created manager {args.email}")
            return 0

        if args.remove:
            for account in remove_unused_demo_accounts(db):
                print(f"removed  {account.label}")
            for account in disable_demo_passwords(db):
                print(f"disabled  {account.label}")
            db.commit()
        left = find_demo_accounts(db)
        for account in left:
            state = "PUBLIC PASSWORD" if account.published_password else "own password"
            print(f"found    {account.label} [{state}] {'keep: ' + account.keep_reason if account.keep_reason else 'unused'}")
        if not left:
            print("No demo accounts.")
        # Non-zero while a published password still opens an account.
        return 1 if any(account.published_password for account in left) else 0


if __name__ == "__main__":
    sys.exit(main())
