from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "app" in data


def test_health_returns_app_name():
    response = client.get("/health")
    data = response.json()
    assert "VMAIL" in data["app"]


def test_docs_available():
    response = client.get("/docs")
    assert response.status_code == 200


def test_register_face_missing_fields():
    response = client.post("/api/v1/auth/register-face", json={})
    assert response.status_code == 422


def test_register_face_invalid_frames():
    response = client.post(
        "/api/v1/auth/register-face",
        json={"frames": [], "full_name": "Test"},
    )
    assert response.status_code == 422


def test_login_missing_fields():
    response = client.post("/api/v1/auth/login", json={})
    assert response.status_code == 422


def test_login_invalid_credentials():
    from app.database import init_db
    init_db()
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "nonexistent_user_12345", "password": "wrong"},
    )
    assert response.status_code == 401


def test_face_status_no_auth():
    response = client.get("/api/v1/face/status")
    assert response.status_code == 401


def test_email_inbox_no_auth():
    response = client.get("/api/v1/email/inbox")
    assert response.status_code == 401


def test_email_summary_no_auth():
    response = client.get("/api/v1/email/summary")
    assert response.status_code == 401
