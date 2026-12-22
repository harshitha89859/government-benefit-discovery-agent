from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_reset_token
from app.models.user import PasswordResetToken, User
from app.services.auth_service import EmailDeliveryService

VALID_USER_PAYLOAD = {
    "full_name": "Aarav Sharma",
    "email": "aarav.sharma@example.com",
    "mobile_number": "9876543210",
    "password": "Citizen@123",
    "confirm_password": "Citizen@123",
    "accept_terms": True,
}


def register_sample_user(client: TestClient, overrides: dict | None = None):
    payload = {**VALID_USER_PAYLOAD, **(overrides or {})}
    return client.post("/api/v1/auth/register", json=payload)


def login_sample_user(
    client: TestClient,
    email: str = VALID_USER_PAYLOAD["email"],
    password: str = VALID_USER_PAYLOAD["password"],
    remember_me: bool = False,
):
    return client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password, "remember_me": remember_me},
    )


def test_successful_registration(client: TestClient, db_session: Session) -> None:
    response = register_sample_user(client)
    assert response.status_code == 201
    data = response.json()
    assert data["message"].startswith("Registration successful")
    assert data["user"]["email"] == "aarav.sharma@example.com"
    assert data["user"]["mobile_number"] == "9876543210"
    assert data["user"]["role"] == "user"
    assert data["user"]["profile"]["profile_completion_percentage"] == 20
    assert "hashed_password" not in data["user"]

    db_user = db_session.scalar(select(User).where(User.email == "aarav.sharma@example.com"))
    assert db_user is not None
    assert db_user.hashed_password != VALID_USER_PAYLOAD["password"]
    assert db_user.hashed_password.startswith("$2")


def test_duplicate_email_registration(client: TestClient) -> None:
    first = register_sample_user(client)
    assert first.status_code == 201

    second = register_sample_user(
        client,
        {"mobile_number": "9123456789", "email": "AARAV.SHARMA@example.com"},
    )
    assert second.status_code == 409
    assert "email" in second.json()["error"]["message"].lower()


def test_duplicate_mobile_registration(client: TestClient) -> None:
    first = register_sample_user(client)
    assert first.status_code == 201

    second = register_sample_user(
        client,
        {"email": "other.citizen@example.com", "mobile_number": "98765 43210"},
    )
    assert second.status_code == 409
    assert "mobile" in second.json()["error"]["message"].lower()


def test_invalid_email_registration(client: TestClient) -> None:
    response = register_sample_user(client, {"email": "not-an-email"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_password_mismatch_registration(client: TestClient) -> None:
    response = register_sample_user(client, {"confirm_password": "Different@123"})
    assert response.status_code == 422
    assert "match" in response.json()["error"]["message"].lower()


def test_terms_not_accepted_registration(client: TestClient) -> None:
    response = register_sample_user(client, {"accept_terms": False})
    assert response.status_code == 422
    assert "terms" in response.json()["error"]["message"].lower()


def test_successful_login_sets_secure_cookies(client: TestClient) -> None:
    register_sample_user(client)
    response = login_sample_user(client, remember_me=True)
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == "aarav.sharma@example.com"

    settings = get_settings()
    assert settings.COOKIE_NAME in response.cookies
    assert settings.CSRF_COOKIE_NAME in response.cookies


def test_invalid_password_login(client: TestClient) -> None:
    register_sample_user(client)
    response = login_sample_user(client, password="WrongPassword@999")
    assert response.status_code == 401
    assert "invalid" in response.json()["error"]["message"].lower()


def test_inactive_user_login(client: TestClient, db_session: Session) -> None:
    register_sample_user(client)
    db_user = db_session.scalar(select(User).where(User.email == VALID_USER_PAYLOAD["email"]))
    assert db_user is not None
    db_user.is_active = False
    db_session.commit()

    response = login_sample_user(client)
    assert response.status_code == 403
    assert "inactive" in response.json()["error"]["message"].lower()


def test_protected_endpoint_without_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_protected_endpoint_with_valid_authentication(client: TestClient) -> None:
    register_sample_user(client)
    login_resp = login_sample_user(client)
    assert login_resp.status_code == 200

    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == VALID_USER_PAYLOAD["email"]


def test_logout_clears_session_and_blocks_protected_routes(client: TestClient) -> None:
    register_sample_user(client)
    login_sample_user(client)

    settings = get_settings()
    csrf_token = client.cookies.get(settings.CSRF_COOKIE_NAME)
    assert csrf_token

    # Mutating cookie-authenticated requests require X-CSRF-Token
    csrf_fail = client.post("/api/v1/auth/logout")
    assert csrf_fail.status_code == 403

    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert logout_resp.status_code == 200

    me_after = client.get("/api/v1/auth/me")
    assert me_after.status_code == 401


def test_forgot_password_and_reset_workflow(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    register_sample_user(client)

    captured_links: list[str] = []

    def fake_send_email(self, *, to_email: str, full_name: str, reset_url: str) -> None:
        captured_links.append(reset_url)

    monkeypatch.setattr(EmailDeliveryService, "send_password_reset_email", fake_send_email)

    forgot_resp = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": VALID_USER_PAYLOAD["email"]},
    )
    assert forgot_resp.status_code == 200
    # Token must never be leaked in API response
    assert "token=" not in forgot_resp.text
    assert len(captured_links) == 1

    parsed_url = urlparse(captured_links[0])
    raw_token = parse_qs(parsed_url.query)["token"][0]

    # Database must store only the SHA-256 hash, never raw token
    token_record = db_session.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == hash_reset_token(raw_token)
        )
    )
    assert token_record is not None
    assert token_record.token_hash != raw_token
    assert token_record.used_at is None

    reset_resp = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "NewCitizen@456",
            "confirm_password": "NewCitizen@456",
        },
    )
    assert reset_resp.status_code == 200

    # Token cannot be reused after password reset
    reuse_resp = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "Another@789",
            "confirm_password": "Another@789",
        },
    )
    assert reuse_resp.status_code == 400

    # Old password fails, new password succeeds
    old_login = login_sample_user(client, password=VALID_USER_PAYLOAD["password"])
    assert old_login.status_code == 401
    new_login = login_sample_user(client, password="NewCitizen@456")
    assert new_login.status_code == 200


def test_expired_reset_token_rejected(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    register_sample_user(client)
    captured_links: list[str] = []

    def fake_send_email(self, *, to_email: str, full_name: str, reset_url: str) -> None:
        captured_links.append(reset_url)

    monkeypatch.setattr(EmailDeliveryService, "send_password_reset_email", fake_send_email)
    client.post("/api/v1/auth/forgot-password", json={"email": VALID_USER_PAYLOAD["email"]})
    raw_token = parse_qs(urlparse(captured_links[0]).query)["token"][0]

    token_record = db_session.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == hash_reset_token(raw_token)
        )
    )
    assert token_record is not None
    token_record.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    db_session.commit()

    expired_resp = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": "NewCitizen@456",
            "confirm_password": "NewCitizen@456",
        },
    )
    assert expired_resp.status_code == 400
    assert "expired" in expired_resp.json()["error"]["message"].lower()
