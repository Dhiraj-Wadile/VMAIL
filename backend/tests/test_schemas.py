import pytest
from pydantic import ValidationError

from app.schemas import (
    ComposeEmail,
    FaceRegisterRequest,
    UserCreate,
    UserLogin,
)


def test_user_create_valid():
    user = UserCreate(full_name="Test User")
    assert user.full_name == "Test User"
    assert user.email is None


def test_user_create_empty_name():
    with pytest.raises(ValidationError):
        UserCreate(full_name="")


def test_user_create_long_name():
    with pytest.raises(ValidationError):
        UserCreate(full_name="x" * 101)


def test_user_create_with_email():
    user = UserCreate(full_name="Test", email="test@example.com")
    assert user.email == "test@example.com"


def test_user_create_invalid_username():
    with pytest.raises(ValidationError):
        UserCreate(full_name="Test", username="ab")


def test_user_create_valid_username():
    user = UserCreate(full_name="Test", username="test_user123")
    assert user.username == "test_user123"


def test_user_create_short_password():
    with pytest.raises(ValidationError):
        UserCreate(full_name="Test", password="12345")


def test_face_register_request_valid():
    req = FaceRegisterRequest(frames=["frame1", "frame2", "frame3"], full_name="Test User")
    assert len(req.frames) == 3
    assert req.full_name == "Test User"


def test_face_register_request_too_few_frames():
    with pytest.raises(ValidationError):
        FaceRegisterRequest(frames=["one", "two"], full_name="Test")


def test_face_register_request_empty_name():
    with pytest.raises(ValidationError):
        FaceRegisterRequest(frames=["a", "b", "c"], full_name="")


def test_user_login_valid():
    login = UserLogin(username="testuser")
    assert login.username == "testuser"
    assert login.password is None


def test_user_login_empty_username():
    with pytest.raises(ValidationError):
        UserLogin(username="")


def test_compose_email_valid():
    email = ComposeEmail(to="user@example.com", subject="Hello", body="Hi there")
    assert email.to == "user@example.com"


def test_compose_email_invalid_to():
    with pytest.raises(ValidationError):
        ComposeEmail(to="not-an-email", subject="Hello", body="Hi")


def test_compose_email_empty_subject():
    with pytest.raises(ValidationError):
        ComposeEmail(to="user@example.com", subject="", body="Hi")
