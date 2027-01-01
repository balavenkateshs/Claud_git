"""Role-based access control.

Roles and their permissions are rows in the database, so administrators can
change them in the UI. This module only resolves and checks them.
Permission codes look like "students:read" or "payments:export".
"""

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Employee, Permission, Role


def effective_permissions(session: Session, employee: Employee) -> set[str]:
    """Union of permissions across all active roles. Inactive employees have none."""
    if not employee.is_active:
        return set()
    stmt = (
        select(Permission.code)
        .join(Role.permissions)
        .join(Role.employees)
        .where(Employee.id == employee.id)
    )
    return set(session.scalars(stmt))


def has_all(granted: Iterable[str], required: Iterable[str]) -> bool:
    granted_set = set(granted)
    return all(code in granted_set for code in required)
