from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.services.profile_service import ProfileService
from tests.test_auth import VALID_USER_PAYLOAD, login_sample_user, register_sample_user

VALID_PROFILE_PAYLOAD = {
    "date_of_birth": "1998-05-14",
    "gender": "female",
    "marital_status": "single",
    "state": "Telangana",
    "district": "Hyderabad",
    "mandal": "Serilingampally",
    "village_or_city": "Gachibowli",
    "pincode": "500032",
    "residential_address": "12-4-88, Telecom Nagar, Gachibowli",
    "highest_qualification": "undergraduate",
    "current_education_status": "completed",
    "course_name": "B.Tech Computer Science",
    "institution_name": "JNTUH",
    "completion_year": 2020,
    "currently_studying": False,
    "occupation_category": "private_employee",
    "occupation": "Software Analyst",
    "employment_status": "employed_full_time",
    "organization_name": "CivicTech Solutions",
    "monthly_income": "45000.00",
    "annual_personal_income": "540000.00",
    "annual_family_income": "820000.00",
    "income_source": "salary",
    "income_category": "5_to_10_lakh",
    "income_disclosure_status": "disclosed",
}


def auth_headers_for_session(client: TestClient) -> dict[str, str]:
    csrf = client.cookies.get(get_settings().CSRF_COOKIE_NAME)
    assert csrf is not None
    return {"X-CSRF-Token": csrf}


def create_logged_in_user(
    client: TestClient,
    *,
    email: str = VALID_USER_PAYLOAD["email"],
    mobile: str = VALID_USER_PAYLOAD["mobile_number"],
    full_name: str = VALID_USER_PAYLOAD["full_name"],
) -> dict[str, str]:
    register_sample_user(
        client,
        {
            "full_name": full_name,
            "email": email,
            "mobile_number": mobile,
        },
    )
    login_resp = login_sample_user(client, email=email)
    assert login_resp.status_code == 200
    return auth_headers_for_session(client)


def test_unauthorized_profile_access_rejected(client: TestClient) -> None:
    assert client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD).status_code == 401
    assert client.get("/api/v1/profiles/me").status_code == 401
    assert client.put("/api/v1/profiles/me", json=VALID_PROFILE_PAYLOAD).status_code == 401
    assert client.patch("/api/v1/profiles/me", json={"district": "Warangal"}).status_code == 401
    assert client.get("/api/v1/profiles/me/completion").status_code == 401


def test_create_and_retrieve_profile_successfully(client: TestClient) -> None:
    headers = create_logged_in_user(client)

    create_resp = client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers)
    assert create_resp.status_code == 201
    created = create_resp.json()

    assert created["personal"]["full_name"] == VALID_USER_PAYLOAD["full_name"]
    assert created["personal"]["email"] == VALID_USER_PAYLOAD["email"]
    assert created["personal"]["email_verified"] is False
    assert created["personal"]["profile_verified"] is False
    assert isinstance(created["personal"]["age"], int) and created["personal"]["age"] >= 25
    assert created["location"]["state"] == "Telangana"
    assert created["location"]["pincode"] == "500032"
    assert created["income"]["currency"] == "INR"
    assert created["completion"]["percentage"] == 100
    assert created["completion"]["sections"]["personal"] == "completed"
    assert created["completion"]["sections"]["family"] == "optional"

    get_resp = client.get("/api/v1/profiles/me")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == created["id"]


def test_duplicate_profile_creation_prevented(client: TestClient) -> None:
    headers = create_logged_in_user(client)
    first = client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers)
    assert first.status_code == 201

    second = client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers)
    assert second.status_code == 409
    assert "already exists" in second.json()["error"]["message"].lower()


def test_update_profile_full_and_partial(client: TestClient) -> None:
    headers = create_logged_in_user(client)
    client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers)

    updated_payload = {
        **VALID_PROFILE_PAYLOAD,
        "district": "Warangal",
        "pincode": "506002",
        "occupation_category": "government_employee",
    }
    put_resp = client.put("/api/v1/profiles/me", json=updated_payload, headers=headers)
    assert put_resp.status_code == 200
    assert put_resp.json()["location"]["district"] == "Warangal"
    assert put_resp.json()["occupation"]["occupation_category"] == "government_employee"

    patch_resp = client.patch(
        "/api/v1/profiles/me",
        json={
            "mandal": "Hanamkonda",
            "organization_name": None,
            "full_name": "Aarav Kumar Sharma",
        },
        headers=headers,
    )
    assert patch_resp.status_code == 200
    patched = patch_resp.json()
    assert patched["location"]["mandal"] == "Hanamkonda"
    assert patched["occupation"]["organization_name"] is None
    assert patched["personal"]["full_name"] == "Aarav Kumar Sharma"
    assert patched["location"]["pincode"] == "506002"


def test_invalid_dob_pincode_and_negative_income_rejected(client: TestClient) -> None:
    headers = create_logged_in_user(client)

    future_dob = (date.today() + timedelta(days=5)).isoformat()
    dob_resp = client.post(
        "/api/v1/profiles/",
        json={**VALID_PROFILE_PAYLOAD, "date_of_birth": future_dob},
        headers=headers,
    )
    assert dob_resp.status_code == 422
    assert "future" in dob_resp.json()["error"]["message"].lower()

    bad_pin_resp = client.post(
        "/api/v1/profiles/",
        json={**VALID_PROFILE_PAYLOAD, "pincode": "012345"},
        headers=headers,
    )
    assert bad_pin_resp.status_code == 422
    assert "pin" in bad_pin_resp.json()["error"]["message"].lower()

    neg_income_resp = client.post(
        "/api/v1/profiles/",
        json={**VALID_PROFILE_PAYLOAD, "annual_family_income": "-5000"},
        headers=headers,
    )
    assert neg_income_resp.status_code == 422
    assert "negative" in neg_income_resp.json()["error"]["message"].lower()


def test_profile_completion_calculation_with_undisclosed_income(client: TestClient) -> None:
    headers = create_logged_in_user(client)

    # Before profile creation
    pre_resp = client.get("/api/v1/profiles/me/completion")
    assert pre_resp.status_code == 200
    assert pre_resp.json()["has_profile"] is False
    assert pre_resp.json()["percentage"] == 0

    minimal_with_undisclosed = {
        "date_of_birth": "1995-08-15",
        "state": "Telangana",
        "district": "Nizamabad",
        "pincode": "503001",
        "highest_qualification": "intermediate_higher_secondary",
        "occupation_category": "farmer",
        "income_disclosure_status": "prefer_not_to_disclose",
    }
    create_resp = client.post(
        "/api/v1/profiles/",
        json=minimal_with_undisclosed,
        headers=headers,
    )
    assert create_resp.status_code == 201
    comp = create_resp.json()["completion"]
    # Prefer not to disclose and optional family must not block 100%
    assert comp["percentage"] == 100
    assert comp["sections"]["income"] == "completed"
    assert comp["sections"]["family"] == "optional"

    # If income is marked disclosed without any value/category, income becomes pending (80%)
    patch_resp = client.patch(
        "/api/v1/profiles/me",
        json={
            "income_disclosure_status": "disclosed",
            "income_category": None,
            "annual_family_income": None,
            "annual_personal_income": None,
        },
        headers=headers,
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["completion"]["percentage"] == 80
    assert patch_resp.json()["completion"]["sections"]["income"] == "pending"


def test_cross_user_profile_isolation(client: TestClient) -> None:
    headers_a = create_logged_in_user(
        client,
        email="citizen.a@example.com",
        mobile="9876543210",
        full_name="Citizen Alpha",
    )
    resp_a = client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers_a)
    assert resp_a.status_code == 201

    # Log in as Citizen Beta in same client session (replaces cookies)
    create_logged_in_user(
        client,
        email="citizen.b@example.com",
        mobile="9123456789",
        full_name="Citizen Beta",
    )
    # Citizen Beta does not have a profile yet and must NOT see Citizen Alpha's profile
    get_b = client.get("/api/v1/profiles/me")
    assert get_b.status_code == 404


def test_ai_service_entry_point_returns_structured_profile(
    client: TestClient,
    db_session,
) -> None:
    headers = create_logged_in_user(client)
    create_resp = client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers)
    assert create_resp.status_code == 201
    user_id = create_resp.json()["user_id"]

    from uuid import UUID

    service = ProfileService(ProfileRepository(db_session), UserRepository(db_session))
    structured = service.get_structured_profile_for_user(UUID(user_id))
    assert structured is not None
    assert structured.location.state == "Telangana"
    assert structured.income.currency == "INR"
