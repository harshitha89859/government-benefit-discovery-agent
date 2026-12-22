import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.permissions import UserRole, require_role
from tests.test_auth import VALID_USER_PAYLOAD, login_sample_user, register_sample_user


def test_get_user_profile_requires_auth(client: TestClient) -> None:
    response = client.get("/api/v1/users/me")
    assert response.status_code == 401


def test_get_and_update_user_basic_profile(client: TestClient) -> None:
    register_sample_user(client)
    login_sample_user(client)

    settings = get_settings()
    csrf_token = client.cookies.get(settings.CSRF_COOKIE_NAME)
    assert csrf_token

    get_resp = client.get("/api/v1/users/me")
    assert get_resp.status_code == 200
    assert get_resp.json()["full_name"] == VALID_USER_PAYLOAD["full_name"]
    assert get_resp.json()["profile"]["preferred_language"] == "en"

    # Mutating request without CSRF token must fail
    no_csrf_resp = client.put(
        "/api/v1/users/me",
        json={"full_name": "Aarav K. Sharma"},
    )
    assert no_csrf_resp.status_code == 403

    update_resp = client.put(
        "/api/v1/users/me",
        headers={"X-CSRF-Token": csrf_token},
        json={
            "full_name": "Aarav K. Sharma",
            "mobile_number": "+919876501234",
            "preferred_language": "hi",
        },
    )
    assert update_resp.status_code == 200
    updated = update_resp.json()
    assert updated["full_name"] == "Aarav K. Sharma"
    assert updated["mobile_number"] == "+919876501234"
    assert updated["profile"]["preferred_language"] == "hi"


def test_update_mobile_conflict_rejected(client: TestClient) -> None:
    register_sample_user(client)
    register_sample_user(
        client,
        {
            "full_name": "Priya Nair",
            "email": "priya.nair@example.com",
            "mobile_number": "9988776655",
        },
    )
    login_sample_user(client, email="priya.nair@example.com")
    csrf_token = client.cookies.get(get_settings().CSRF_COOKIE_NAME)

    conflict_resp = client.put(
        "/api/v1/users/me",
        headers={"X-CSRF-Token": csrf_token},
        json={"mobile_number": VALID_USER_PAYLOAD["mobile_number"]},
    )
    assert conflict_resp.status_code == 409


def test_role_based_access_guard() -> None:
    require_role(UserRole.ADMIN.value, (UserRole.ADMIN,))
    with pytest.raises(HTTPException) as exc_info:
        require_role(UserRole.USER.value, (UserRole.ADMIN,))
    assert exc_info.value.status_code == 403
