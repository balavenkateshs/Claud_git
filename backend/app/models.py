"""Core tables for Phase 2.

Separation rules from the design pack (section 7):
- Student records, enrollments, payments and AD accounts are separate tables.
- Payments and audit logs are append-only. Corrections are new rows.
- Money is stored as integer paise.
- Course, fee and OU values are data rows, never constants in code.
"""

import datetime as dt
import uuid

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


def _now() -> Mapped[dt.datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        UniqueConstraint("mobile_number", name="uq_students_mobile"),
        UniqueConstraint("email", name="uq_students_email"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    student_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # STU-nnnnn
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    mobile_number: Mapped[str] = mapped_column(String(15), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    email_verified_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    address: Mapped[str] = mapped_column(Text, nullable=False)
    whatsapp_number: Mapped[str | None] = mapped_column(String(15))
    whatsapp_same_as_mobile: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    date_of_birth: Mapped[dt.date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String(30))
    # Aadhaar is optional. Only a masked value or a token is ever stored.
    aadhaar_token: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[dt.datetime] = _now()

    enrollments: Mapped[list["Enrollment"]] = relationship(back_populates="student")


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[uuid.UUID] = _uuid_pk()
    course_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)  # e.g. SAP-MM-001
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    duration_weeks: Mapped[int | None] = mapped_column(Integer)
    # Availability and registration are separate, per design pack section 3.
    availability: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    registration_status: Mapped[str] = mapped_column(String(20), default="closed", nullable=False)
    ad_ou_dn: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[dt.datetime] = _now()

    __table_args__ = (
        CheckConstraint(
            "availability IN ('active', 'inactive', 'archived')", name="ck_courses_availability"
        ),
        CheckConstraint(
            "registration_status IN ('open', 'closed', 'waitlist')",
            name="ck_courses_registration_status",
        ),
    )


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("student_id", "course_id", name="uq_enrollment_student_course"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id"), nullable=False)
    course_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("courses.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="enrolled", nullable=False)
    final_fee_paise: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    created_at: Mapped[dt.datetime] = _now()

    student: Mapped[Student] = relationship(back_populates="enrollments")


class Payment(Base):
    """Append-only. A correction is a new row that reverses or adjusts another."""

    __tablename__ = "payments"
    __table_args__ = (CheckConstraint("amount_paise <> 0", name="ck_payments_nonzero"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("enrollments.id"), nullable=False)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    method: Mapped[str] = mapped_column(String(30), nullable=False)  # cash, upi, bank transfer, ...
    reference: Mapped[str | None] = mapped_column(String(100))
    receipt_number: Mapped[str | None] = mapped_column(String(50), unique=True)
    collected_by: Mapped[str] = mapped_column(String(100), nullable=False)
    verified_by: Mapped[str | None] = mapped_column(String(100))
    reverses_payment_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("payments.id"))
    created_at: Mapped[dt.datetime] = _now()


class AdAccount(Base):
    """One AD account per student, kept apart from enrollments and payments."""

    __tablename__ = "ad_accounts"
    __table_args__ = (UniqueConstraint("student_id", "domain", name="uq_ad_account_student_domain"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id"), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)
    sam_account_name: Mapped[str | None] = mapped_column(String(64))
    upn: Mapped[str | None] = mapped_column(String(255))
    provisioning_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    account_expires_on: Mapped[dt.date | None] = mapped_column(Date)
    last_job_id: Mapped[str | None] = mapped_column(String(100))
    last_error: Mapped[str | None] = mapped_column(Text)
    last_synced_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))


class AuditLog(Base):
    """Append-only activity record. Rows are never updated or deleted."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    changes: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[dt.datetime] = _now()


# ---- Access control (Phase 2) -------------------------------------------------

role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", Uuid, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", Uuid, ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
)

employee_roles = Table(
    "employee_roles",
    Base.metadata,
    Column("employee_id", Uuid, ForeignKey("employees.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", Uuid, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[uuid.UUID] = _uuid_pk()
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[dt.datetime] = _now()

    roles: Mapped[list["Role"]] = relationship(secondary=employee_roles, back_populates="employees")


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = _uuid_pk()
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    permissions: Mapped[list["Permission"]] = relationship(secondary=role_permissions, back_populates="roles")
    employees: Mapped[list[Employee]] = relationship(secondary=employee_roles, back_populates="roles")


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[uuid.UUID] = _uuid_pk()
    code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)  # e.g. students:read
    description: Mapped[str | None] = mapped_column(String(300))

    roles: Mapped[list[Role]] = relationship(secondary=role_permissions, back_populates="permissions")
