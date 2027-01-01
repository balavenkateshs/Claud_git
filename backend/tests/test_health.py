from fastapi.testclient import TestClient

from app.main import create_app


def test_health_returns_ok():
    client = TestClient(create_app())
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_settings_have_no_hardcoded_course_or_fee_data():
    from app.config import Settings

    fields = set(Settings.model_fields)
    assert not any("course" in name or "fee" in name for name in fields)
