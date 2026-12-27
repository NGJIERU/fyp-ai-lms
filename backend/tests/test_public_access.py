"""
Tests for what the public API must refuse: self-assigned roles and running code.
"""
import pytest

from app.core.config import Settings, settings
from app.models import User, UserRole

REGISTER_URL = "/api/v1/auth/register"
PASSWORD = "test-password-123"


def register(client, email="new@example.com", **extra):
    return client.post(REGISTER_URL, json={"email": email, "password": PASSWORD, **extra})


@pytest.mark.parametrize("role", ["super_admin", "lecturer", "student"])
def test_register_always_creates_student(client, db, role):
    response = register(client, role=role)

    assert response.status_code == 200
    assert response.json()["role"] == "student"
    user = db.query(User).filter(User.email == "new@example.com").one()
    assert user.role == UserRole.STUDENT


def test_register_ignores_is_active(client):
    response = register(client, is_active=False)

    assert response.status_code == 200
    assert response.json()["is_active"] is True


@pytest.fixture
def student_headers(client):
    register(client)
    response = client.post(
        "/api/v1/auth/login", data={"username": "new@example.com", "password": PASSWORD}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_code_execution_is_off_by_default():
    assert Settings.model_fields["ENABLE_CODE_EXECUTION"].default is False


@pytest.mark.parametrize(
    "url, body",
    [
        (
            "/api/v1/tutor/check-answer",
            {
                "question_type": "python_code",
                "question": {"function_name": "f", "test_cases": [{"input": [], "expected": 1}]},
                "student_answer": "def f(): return 1",
                "course_id": 1,
                "week_number": 1,
            },
        ),
        (
            "/api/v1/tutor/code/execute",
            {
                "code": "def f(): return 1",
                "function_name": "f",
                "test_cases": [{"input": [], "expected": 1}],
            },
        ),
    ],
)
def test_code_answers_rejected_when_disabled(client, student_headers, monkeypatch, url, body):
    monkeypatch.setattr(settings, "ENABLE_CODE_EXECUTION", False)

    response = client.post(url, json=body, headers=student_headers)

    assert response.status_code == 403
