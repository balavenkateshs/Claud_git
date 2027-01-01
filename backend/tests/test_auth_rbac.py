import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.db import Base
from app.rbac import effective_permissions, has_all
from app.security import hash_password, verify_password


@pytest.fixture()
def session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as s:
        yield s
    engine.dispose()


def _perm(code):
    return models.Permission(code=code)


def test_password_hash_verifies_and_is_salted():
    first = hash_password("correct horse battery")
    second = hash_password("correct horse battery")
    assert first != second  # different salt each time
    assert verify_password("correct horse battery", first)
    assert not verify_password("wrong horse battery!", first)


def test_short_password_is_rejected():
    with pytest.raises(ValueError):
        hash_password("short")


def test_malformed_stored_hash_fails_safely():
    assert verify_password("anything at all 123", "not-a-hash") is False


def test_plaintext_is_never_stored():
    stored = hash_password("correct horse battery")
    assert "correct horse battery" not in stored


def test_permissions_are_the_union_of_roles(session):
    read, export, approve = _perm("students:read"), _perm("payments:export"), _perm("approvals:approve")
    viewer = models.Role(name="Viewer", permissions=[read])
    finance = models.Role(name="Finance", permissions=[export])
    emp = models.Employee(
        username="staff1", full_name="Staff One",
        password_hash=hash_password("correct horse battery"), roles=[viewer, finance],
    )
    session.add_all([read, export, approve, viewer, finance, emp])
    session.commit()

    granted = effective_permissions(session, emp)
    assert granted == {"students:read", "payments:export"}
    assert has_all(granted, ["students:read"])
    assert not has_all(granted, ["approvals:approve"])


def test_inactive_employee_gets_no_permissions(session):
    read = _perm("students:read")
    role = models.Role(name="Viewer", permissions=[read])
    emp = models.Employee(
        username="left1", full_name="Left One",
        password_hash=hash_password("correct horse battery"), roles=[role], is_active=False,
    )
    session.add_all([read, role, emp])
    session.commit()
    assert effective_permissions(session, emp) == set()


def test_roles_can_be_changed_without_code(session):
    read = _perm("students:read")
    role = models.Role(name="Support", permissions=[])
    emp = models.Employee(
        username="sup1", full_name="Support One",
        password_hash=hash_password("correct horse battery"), roles=[role],
    )
    session.add_all([read, role, emp])
    session.commit()
    assert effective_permissions(session, emp) == set()

    role.permissions.append(read)  # an admin grants a permission in the UI
    session.commit()
    assert effective_permissions(session, emp) == {"students:read"}
    assert session.scalars(select(models.Role)).one().name == "Support"
