import datetime as dt
import uuid

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.db import Base


@pytest.fixture()
def session():
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _):  # SQLite ignores foreign keys unless enabled
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    maker = sessionmaker(bind=engine, expire_on_commit=False)
    with maker() as s:
        yield s
    engine.dispose()


def _student(code="STU-00001", mobile="9000000001", email="a@example.com"):
    return models.Student(
        student_code=code,
        first_name="Asha",
        last_name="Kumar",
        mobile_number=mobile,
        email=email,
        address="1 Main Road",
    )


def _course(code="SAP-MM-001"):
    return models.Course(course_code=code, name="SAP MM", category="Functional")


def test_student_mobile_and_email_are_unique(session: Session):
    session.add(_student())
    session.commit()
    session.add(_student(code="STU-00002", email="b@example.com"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_one_enrollment_per_student_and_course(session: Session):
    student, course = _student(), _course()
    session.add_all([student, course])
    session.commit()
    session.add(models.Enrollment(student_id=student.id, course_id=course.id))
    session.commit()
    session.add(models.Enrollment(student_id=student.id, course_id=course.id))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_course_status_values_are_constrained(session: Session):
    bad = _course()
    bad.registration_status = "maybe"
    session.add(bad)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_reversal_keeps_original_payment(session: Session):
    student, course = _student(), _course()
    session.add_all([student, course])
    session.commit()
    enrollment = models.Enrollment(student_id=student.id, course_id=course.id)
    session.add(enrollment)
    session.commit()

    original = models.Payment(
        enrollment_id=enrollment.id, amount_paise=500_000, method="upi",
        receipt_number="RCT-0001", collected_by="finance1",
    )
    session.add(original)
    session.commit()

    reversal = models.Payment(
        enrollment_id=enrollment.id, amount_paise=-500_000, method="upi",
        collected_by="finance1", reverses_payment_id=original.id,
    )
    session.add(reversal)
    session.commit()

    rows = session.scalars(select(models.Payment)).all()
    assert len(rows) == 2
    assert sum(p.amount_paise for p in rows) == 0


def test_zero_amount_payment_is_rejected(session: Session):
    student, course = _student(), _course()
    session.add_all([student, course])
    session.commit()
    enrollment = models.Enrollment(student_id=student.id, course_id=course.id)
    session.add(enrollment)
    session.commit()
    session.add(models.Payment(enrollment_id=enrollment.id, amount_paise=0, method="cash", collected_by="x"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_ad_account_is_separate_from_enrollments(session: Session):
    student = _student()
    session.add(student)
    session.commit()
    session.add(models.AdAccount(student_id=student.id, domain="corp.example", provisioning_status="pending"))
    session.commit()
    account = session.scalars(select(models.AdAccount)).one()
    assert account.student_id == student.id
    assert account.account_expires_on is None


def test_audit_log_accepts_json_changes(session: Session):
    session.add(models.AuditLog(actor="admin1", action="update", entity="course", entity_id=str(uuid.uuid4()),
                                changes={"registration_status": ["closed", "open"]}))
    session.commit()
    entry = session.scalars(select(models.AuditLog)).one()
    assert entry.changes["registration_status"] == ["closed", "open"]
    assert isinstance(entry.created_at, dt.datetime)
