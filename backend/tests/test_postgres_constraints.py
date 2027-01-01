"""Runs the core constraints against real PostgreSQL.

Skipped unless SAP_TEST_DATABASE_URL is set, for example:
    SAP_TEST_DATABASE_URL=postgresql+psycopg://sap:sap@localhost:5432/sap_test pytest
The test drops and recreates every table in that database, so never point it at real data.
"""

import os

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app import models
from app.db import Base

URL = os.environ.get("SAP_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="SAP_TEST_DATABASE_URL not set")


@pytest.fixture()
def session():
    engine = create_engine(URL)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as s:
        yield s
    Base.metadata.drop_all(engine)
    engine.dispose()


def _student(code, mobile, email):
    return models.Student(student_code=code, first_name="A", last_name="B",
                          mobile_number=mobile, email=email, address="x")


def test_duplicate_mobile_is_rejected_by_postgres(session):
    session.add(_student("STU-1", "9000000001", "a@example.com"))
    session.commit()
    session.add(_student("STU-2", "9000000001", "b@example.com"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_zero_payment_is_rejected_by_postgres(session):
    student = _student("STU-3", "9000000003", "c@example.com")
    course = models.Course(course_code="SAP-X-1", name="X", category="Functional")
    session.add_all([student, course])
    session.commit()
    enrollment = models.Enrollment(student_id=student.id, course_id=course.id)
    session.add(enrollment)
    session.commit()
    session.add(models.Payment(enrollment_id=enrollment.id, amount_paise=0, method="cash", collected_by="x"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_reversal_row_round_trips(session):
    student = _student("STU-4", "9000000004", "d@example.com")
    course = models.Course(course_code="SAP-X-2", name="X", category="Functional")
    session.add_all([student, course])
    session.commit()
    enrollment = models.Enrollment(student_id=student.id, course_id=course.id)
    session.add(enrollment)
    session.commit()
    original = models.Payment(enrollment_id=enrollment.id, amount_paise=100_00, method="upi", collected_by="f")
    session.add(original)
    session.commit()
    session.add(models.Payment(enrollment_id=enrollment.id, amount_paise=-100_00, method="upi",
                               collected_by="f", reverses_payment_id=original.id))
    session.commit()
    assert sum(p.amount_paise for p in session.scalars(select(models.Payment))) == 0
