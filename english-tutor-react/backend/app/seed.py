from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from .database import SessionLocal, engine
from .models import Activity, Base, Course, Prize
from .student_identity import backfill_session_student_names

COURSE_G9 = UUID("11111111-1111-1111-1111-111111111111")
COURSE_G12 = UUID("22222222-2222-2222-2222-222222222222")

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = Path(__file__).resolve().parents[2]


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        patch_db_defaults(db)
        ensure_courses(db)
        seed_lessons_if_empty(db)
        ensure_family_catalog(db)
    finally:
        db.close()


def _ddl(db: Session, sql: str) -> None:
    conn = db.connection()
    try:
        conn.exec_driver_sql(sql)
        db.commit()
    except Exception:
        db.rollback()


def _replace_fk(db: Session, table: str, column: str, target_table: str, ondelete: str) -> None:
    _ddl(
        db,
        f"""
        DO $$
        DECLARE r record;
        BEGIN
          FOR r IN
            SELECT c.conname
            FROM pg_constraint c
            JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY (c.conkey)
            WHERE c.conrelid = '{table}'::regclass
              AND c.contype = 'f'
              AND a.attname = '{column}'
          LOOP
            EXECUTE format('ALTER TABLE {table} DROP CONSTRAINT %I', r.conname);
          END LOOP;
        END $$;
        """,
    )
    _ddl(
        db,
        f"ALTER TABLE {table} ADD CONSTRAINT {table}_{column}_fkey "
        f"FOREIGN KEY ({column}) REFERENCES {target_table}(id) ON DELETE {ondelete}",
    )


def _ensure_student_schema(db: Session) -> None:
    """Allow unassigned students and let roster rows be deleted without leftover FKs."""
    _ddl(db, "ALTER TABLE students ALTER COLUMN teacher_id DROP NOT NULL")
    _replace_fk(db, "students", "teacher_id", "profiles", "SET NULL")
    _replace_fk(db, "students", "user_id", "profiles", "SET NULL")
    _ddl(db, "ALTER TABLE lesson_sessions ALTER COLUMN student_id DROP NOT NULL")
    _replace_fk(db, "lesson_sessions", "student_id", "students", "SET NULL")
    _replace_fk(db, "student_scores", "student_id", "students", "CASCADE")
    _replace_fk(db, "parent_students", "student_id", "students", "CASCADE")
    _replace_fk(db, "credit_ledger", "student_id", "students", "SET NULL")
    _replace_fk(db, "public_spotlights", "student_id", "students", "CASCADE")
    _ddl(
        db,
        """
        DO $$
        DECLARE r record;
        BEGIN
          FOR r IN
            SELECT c.conname
            FROM pg_constraint c
            WHERE c.conrelid = 'students'::regclass
              AND c.contype = 'u'
              AND pg_get_constraintdef(c.oid) ILIKE '%teacher_id%'
              AND pg_get_constraintdef(c.oid) ILIKE '%full_name%'
          LOOP
            EXECUTE format('ALTER TABLE students DROP CONSTRAINT %I', r.conname);
          END LOOP;
        END $$;
        """,
    )
    _ddl(
        db,
        "CREATE UNIQUE INDEX IF NOT EXISTS students_teacher_id_full_name_uidx "
        "ON students (teacher_id, lower(full_name)) WHERE teacher_id IS NOT NULL",
    )
    _ddl(db, "CREATE INDEX IF NOT EXISTS lesson_sessions_student_idx ON lesson_sessions (student_id)")
    try:
        backfill_session_student_names(db)
        db.commit()
    except Exception:
        db.rollback()


def patch_db_defaults(db: Session) -> None:
    """Match Supabase schema: raw SQL inserts omit id and rely on gen_random_uuid()."""
    conn = db.connection()
    try:
        conn.exec_driver_sql("ALTER TYPE app_role ADD VALUE IF NOT EXISTS 'student'")
        db.commit()
    except Exception:
        db.rollback()
    conn = db.connection()
    try:
        conn.exec_driver_sql("ALTER TYPE app_role ADD VALUE IF NOT EXISTS 'parent'")
        db.commit()
    except Exception:
        db.rollback()
    conn = db.connection()
    try:
        conn.exec_driver_sql("ALTER TYPE app_role ADD VALUE IF NOT EXISTS 'operations'")
        db.commit()
    except Exception:
        db.rollback()
    conn = db.connection()
    for table in (
        "lessons",
        "teacher_course_assignments",
        "lesson_sessions",
        "students",
        "notifications",
        "student_scores",
        "parent_students",
        "credit_ledger",
        "memberships",
        "subscriptions",
        "payment_intents",
        "public_spotlights",
        "activities",
        "prizes",
        "prize_redemptions",
        "weekly_schedule_slots",
    ):
        try:
            conn.exec_driver_sql(
                f"ALTER TABLE {table} ALTER COLUMN id SET DEFAULT gen_random_uuid()"
            )
        except Exception:
            db.rollback()
            conn = db.connection()
    conn.exec_driver_sql(
        "ALTER TABLE profiles ADD COLUMN IF NOT EXISTS can_access_math_grade12 boolean NOT NULL DEFAULT false"
    )
    conn.exec_driver_sql(
        "ALTER TABLE profiles ADD COLUMN IF NOT EXISTS can_access_physics_grade12 boolean NOT NULL DEFAULT false"
    )
    conn.exec_driver_sql(
        "ALTER TABLE students ADD COLUMN IF NOT EXISTS user_id uuid UNIQUE REFERENCES profiles(id) ON DELETE SET NULL"
    )
    conn.exec_driver_sql(
        "ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS student_id uuid REFERENCES students(id) ON DELETE SET NULL"
    )
    conn.exec_driver_sql(
        "ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS homework_assigned text NOT NULL DEFAULT ''"
    )
    conn.exec_driver_sql(
        "ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS hours numeric(4,2)"
    )
    conn.exec_driver_sql("ALTER TABLE lesson_sessions ALTER COLUMN lesson_id DROP NOT NULL")
    conn.exec_driver_sql(
        "ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS course_title text NOT NULL DEFAULT ''"
    )
    conn.exec_driver_sql(
        "ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS unit_label text NOT NULL DEFAULT ''"
    )
    conn.exec_driver_sql("ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS unit_number integer")
    conn.exec_driver_sql(
        "ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'completed'"
    )
    conn.exec_driver_sql(
        "ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS started_at timestamptz"
    )
    conn.exec_driver_sql(
        "ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS ended_at timestamptz"
    )
    conn.exec_driver_sql(
        "ALTER TABLE lesson_sessions ADD COLUMN IF NOT EXISTS note_tags jsonb NOT NULL DEFAULT '[]'::jsonb"
    )
    conn.exec_driver_sql(
        "CREATE UNIQUE INDEX IF NOT EXISTS lesson_sessions_one_in_progress_per_teacher "
        "ON lesson_sessions (teacher_id) WHERE status = 'in_progress'"
    )
    conn.exec_driver_sql(
        "CREATE INDEX IF NOT EXISTS lesson_sessions_latest_completed_per_teacher "
        "ON lesson_sessions (teacher_id, ended_at DESC NULLS LAST, created_at DESC) "
        "WHERE status = 'completed'"
    )
    conn.exec_driver_sql(
        "CREATE UNIQUE INDEX IF NOT EXISTS students_user_id_uidx ON students (user_id) WHERE user_id IS NOT NULL"
    )
    conn.exec_driver_sql("ALTER TABLE users ALTER COLUMN email DROP NOT NULL")
    conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS phone text")
    conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS family_code text")
    conn.exec_driver_sql(
        "CREATE UNIQUE INDEX IF NOT EXISTS users_phone_uidx ON users (phone) WHERE phone IS NOT NULL"
    )
    conn.exec_driver_sql(
        "CREATE UNIQUE INDEX IF NOT EXISTS users_family_code_uidx ON users (family_code) WHERE family_code IS NOT NULL"
    )
    conn.exec_driver_sql(
        "ALTER TABLE activities ADD COLUMN IF NOT EXISTS credit_award integer NOT NULL DEFAULT 20"
    )
    db.commit()
    _ensure_student_schema(db)


def ensure_courses(db: Session) -> None:
    """Always ensure the two curriculum courses exist (course assignment and the lesson seed point at them)."""
    rows = [
        (COURSE_G9, "grade_9", "Grade 9 English", "9"),
        (COURSE_G12, "grade_12", "Grade 12 English", "12"),
    ]
    changed = False
    for course_id, code, title, grade in rows:
        if db.query(Course).filter(Course.id == course_id).first():
            continue
        db.add(Course(id=course_id, code=code, title=title, grade=grade))
        changed = True
    if changed:
        db.commit()


def ensure_family_catalog(db: Session) -> None:
    from datetime import UTC, datetime, timedelta

    if db.query(Prize).count() == 0:
        db.add_all(
            [
                Prize(
                    title="خصم الحصة التالية",
                    description="يُطبَّق في المركز على الباقة القادمة حسب بطاقتك.",
                    credit_cost=80,
                    sort_order=1,
                ),
                Prize(
                    title="حصة تجريبية للأخ/الأخت",
                    description="دعوة أخ أو أخت لحضور حصة تعريفية.",
                    credit_cost=150,
                    sort_order=2,
                ),
                Prize(
                    title="ظهور في كينز تُضيء",
                    description="بطاقة شرف على الصفحة العامة (بدون درجات).",
                    credit_cost=40,
                    sort_order=3,
                ),
                Prize(
                    title="حقيبة كينز",
                    description="هدية رمزية من المركز عند التوفر.",
                    credit_cost=220,
                    sort_order=4,
                ),
            ]
        )
    if db.query(Activity).count() == 0:
        soon = datetime.now(UTC) + timedelta(days=10)
        db.add_all(
            [
                Activity(
                    title="يوم الأهل المفتوح",
                    description="لقاء قصير مع المعلّمين ومتابعة تقدّم الأبناء.",
                    starts_at=soon,
                    location="مركز كينز",
                    credit_award=20,
                    sort_order=1,
                ),
                Activity(
                    title="مسابقة المحادثة الإنجليزية",
                    description="تحدٍ ودي للطلاب النشطين في المحادثة.",
                    starts_at=soon + timedelta(days=14),
                    location="قاعة كينز",
                    credit_award=25,
                    sort_order=2,
                ),
                Activity(
                    title="ورشة مهارات المستقبل",
                    description="جلسة قصيرة في التفكير والثقة قبل الامتحانات.",
                    starts_at=soon + timedelta(days=28),
                    location="أونلاين + المركز",
                    credit_award=20,
                    sort_order=3,
                ),
            ]
        )
    db.commit()


def seed_lessons_if_empty(db: Session) -> None:
    from .models import Lesson

    if db.query(Lesson).count() > 0:
        return

    seed_path = BACKEND_DIR / "sql" / "seed_lessons.sql"
    if not seed_path.exists():
        seed_path = PROJECT_DIR / "supabase" / "seed.sql"
    if not seed_path.exists():
        return

    sql = seed_path.read_text(encoding="utf-8")
    # Raw driver SQL — seed file contains JSON with ":" that text() would treat as binds.
    db.connection().exec_driver_sql(sql)
    db.commit()
