from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.permissions import UserRole
from app.models.scheme import Scheme
from app.models.user import User
from tests.test_auth import VALID_USER_PAYLOAD, login_sample_user
from tests.test_profiles import auth_headers_for_session, create_logged_in_user
from tests.test_scheme_retrieval import seed_schemes_for_tests


def _promote_user_to_admin(db_session, email: str) -> User:
    user = db_session.scalar(select(User).where(User.email == email))
    assert user is not None
    user.role = UserRole.ADMIN.value
    db_session.commit()
    db_session.refresh(user)
    return user


def test_admin_management_requires_auth_and_admin_role(
    client: TestClient,
    db_session,
) -> None:
    # Unauthenticated calls must return 401
    assert client.get("/api/v1/admin/management/overview").status_code == 401
    assert client.get("/api/v1/admin/management/users").status_code == 401
    assert client.get("/api/v1/admin/management/schemes").status_code == 401

    # Citizen user without admin role must receive 403
    create_logged_in_user(client)
    assert client.get("/api/v1/admin/management/overview").status_code == 403
    assert client.get("/api/v1/admin/management/users").status_code == 403
    assert client.get("/api/v1/admin/management/schemes").status_code == 403


def test_admin_overview_and_user_governance_flow(
    client: TestClient,
    db_session,
) -> None:
    seed_schemes_for_tests(db_session)

    # Create standard citizen account
    citizen_email = "citizen.mod10@example.com"
    citizen_mobile = "9876500111"
    create_logged_in_user(client, email=citizen_email, mobile=citizen_mobile)

    # Create and promote administrator account
    admin_email = "admin.mod10@example.com"
    admin_mobile = "9876500222"
    create_logged_in_user(client, email=admin_email, mobile=admin_mobile)
    admin_user = _promote_user_to_admin(db_session, admin_email)

    login_sample_user(
        client,
        email=admin_email,
        password=VALID_USER_PAYLOAD["password"],
    )
    headers = auth_headers_for_session(client)

    # Overview reflects users and seeded schemes
    overview_resp = client.get("/api/v1/admin/management/overview")
    assert overview_resp.status_code == 200
    stats = overview_resp.json()
    assert stats["total_users"] == 2
    assert stats["admin_users"] == 1
    assert stats["total_schemes"] >= 1

    # List users without exposing password hash
    users_resp = client.get(
        "/api/v1/admin/management/users",
        params={"search": citizen_email},
    )
    assert users_resp.status_code == 200
    users_data = users_resp.json()
    assert users_data["total"] == 1
    citizen_item = users_data["items"][0]
    assert citizen_item["email"] == citizen_email
    assert "hashed_password" not in citizen_item

    # Self-demotion or self-deactivation is blocked cleanly
    self_demote = client.patch(
        f"/api/v1/admin/management/users/{admin_user.id}",
        json={"role": "user"},
        headers=headers,
    )
    assert self_demote.status_code == 400

    self_deactivate = client.patch(
        f"/api/v1/admin/management/users/{admin_user.id}",
        json={"is_active": False},
        headers=headers,
    )
    assert self_deactivate.status_code == 400

    # Promote citizen -> admin and deactivate -> reactivate citizen
    promote_resp = client.patch(
        f"/api/v1/admin/management/users/{citizen_item['id']}",
        json={"role": "admin", "is_active": False},
        headers=headers,
    )
    assert promote_resp.status_code == 200
    assert promote_resp.json()["role"] == "admin"
    assert promote_resp.json()["is_active"] is False

    # Inactive user cannot log in
    inactive_login = login_sample_user(
        client,
        email=citizen_email,
        password=VALID_USER_PAYLOAD["password"],
    )
    assert inactive_login.status_code == 403

    # Log back in as active admin and restore citizen role + active state
    login_sample_user(
        client,
        email=admin_email,
        password=VALID_USER_PAYLOAD["password"],
    )
    headers = auth_headers_for_session(client)
    restore_resp = client.patch(
        f"/api/v1/admin/management/users/{citizen_item['id']}",
        json={"role": "user", "is_active": True},
        headers=headers,
    )
    assert restore_resp.status_code == 200
    assert restore_resp.json()["role"] == "user"
    assert restore_resp.json()["is_active"] is True


def test_admin_scheme_governance_and_domain_validation(
    client: TestClient,
    db_session,
) -> None:
    seed_schemes_for_tests(db_session)

    admin_email = "scheme.admin@example.com"
    create_logged_in_user(client, email=admin_email, mobile="9876500333")
    _promote_user_to_admin(db_session, admin_email)
    login_sample_user(
        client,
        email=admin_email,
        password=VALID_USER_PAYLOAD["password"],
    )
    headers = auth_headers_for_session(client)

    list_resp = client.get("/api/v1/admin/management/schemes")
    assert list_resp.status_code == 200
    schemes = list_resp.json()["items"]
    assert len(schemes) >= 1
    target_scheme = schemes[0]

    # Mark scheme as needs_review & inactive, then re-verify
    review_resp = client.patch(
        f"/api/v1/admin/management/schemes/{target_scheme['id']}",
        json={"verification_status": "needs_review", "is_active": False},
        headers=headers,
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["verification_status"] == "needs_review"
    assert review_resp.json()["is_active"] is False

    # Filter schemes by verification_status=needs_review
    filtered_resp = client.get(
        "/api/v1/admin/management/schemes",
        params={"verification_status": "needs_review"},
    )
    assert filtered_resp.status_code == 200
    assert any(s["id"] == target_scheme["id"] for s in filtered_resp.json()["items"])

    # Reject unapproved portal domain
    bad_url_resp = client.patch(
        f"/api/v1/admin/management/schemes/{target_scheme['id']}",
        json={"official_url": "https://unverified-unofficial-site.example.org/apply"},
        headers=headers,
    )
    assert bad_url_resp.status_code == 422

    # Verify with approved gov domain
    verify_resp = client.patch(
        f"/api/v1/admin/management/schemes/{target_scheme['id']}",
        json={
            "verification_status": "verified",
            "is_active": True,
            "official_url": "https://myscheme.gov.in/schemes/updated-portal",
        },
        headers=headers,
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["verification_status"] == "verified"
    assert verify_resp.json()["is_active"] is True
    assert (
        db_session.scalar(select(Scheme).where(Scheme.id == UUID(target_scheme["id"]))).is_active
        is True
    )
