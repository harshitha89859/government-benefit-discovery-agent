import json
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.agents.llm_client import LLMService
from app.api.v1 import eligibility as eligibility_api
from app.core.permissions import UserRole
from app.models.user import User
from app.rag.seed_eligibility_rules import seed_verified_eligibility_rules
from app.repositories.eligibility_assessment_repository import EligibilityAssessmentRepository
from app.repositories.eligibility_rule_repository import EligibilityRuleRepository
from app.repositories.scheme_repository import SchemeRepository
from app.services.eligibility_service import EligibilityService
from tests.test_profiles import VALID_PROFILE_PAYLOAD, create_logged_in_user
from tests.test_scheme_retrieval import seed_schemes_for_tests


class FakeEligibilityLLM:
    """Mock LLM returning plain-English explanation (must never override rule outcome)."""

    def invoke(self, messages):
        return json.dumps(
            {
                "simple_explanation": "You meet all verified student scholarship criteria in Telangana.",
                "recommendations": [
                    "Keep your bonafide and income certificates ready.",
                    "Submit via the Telangana ePASS portal.",
                ],
            }
        )


def test_eligibility_endpoints_require_authentication(client: TestClient) -> None:
    fake_id = "00000000-0000-0000-0000-000000000001"
    assert client.post(f"/api/v1/eligibility/analyze/{fake_id}").status_code == 401
    assert client.get("/api/v1/eligibility/assessments").status_code == 401
    assert client.get(f"/api/v1/eligibility/assessments/{fake_id}").status_code == 401
    assert client.get(f"/api/v1/eligibility/schemes/{fake_id}/requirements").status_code == 401
    assert client.post(f"/api/v1/eligibility/assessments/{fake_id}/refresh").status_code == 401
    assert client.get(f"/api/v1/admin/eligibility-rules/{fake_id}").status_code == 401


def test_full_eligibility_analysis_history_refresh_and_cross_user_isolation(
    client: TestClient,
    db_session,
) -> None:
    seed_schemes_for_tests(db_session)
    rules_created = seed_verified_eligibility_rules(db_session)
    assert rules_created >= 10

    epass = SchemeRepository(db_session).get_by_code("TG-EPASS-SCHOLARSHIP")
    assert epass is not None

    headers = create_logged_in_user(client)

    # 1. Create student profile in Telangana WITHOUT family income initially -> NEEDS_MORE_INFORMATION
    incomplete_student = {
        **VALID_PROFILE_PAYLOAD,
        "state": "Telangana",
        "district": "Hyderabad",
        "highest_qualification": "undergraduate",
        "current_education_status": "currently_enrolled",
        "currently_studying": True,
        "completion_year": 2027,
        "occupation_category": "student",
        "occupation": "Student",
        "annual_personal_income": None,
        "annual_family_income": None,
        "income_category": None,
        "income_disclosure_status": "disclosed",
    }
    assert client.post("/api/v1/profiles/", json=incomplete_student, headers=headers).status_code == 201

    req_resp = client.get(f"/api/v1/eligibility/schemes/{epass.id}/requirements")
    assert req_resp.status_code == 200
    assert len(req_resp.json()["rules"]) >= 4

    analyze_resp = client.post(
        f"/api/v1/eligibility/analyze/{epass.id}",
        headers=headers,
    )
    assert analyze_resp.status_code == 201
    first_report = analyze_resp.json()
    assert first_report["overall_result"] == "NEEDS_MORE_INFORMATION"
    assert len(first_report["missing_information"]) == 1
    assert first_report["missing_information"][0]["profile_field"] == "income.annual_family_income"

    # 2. Update citizen profile with annual family income, then refresh assessment -> POTENTIALLY_ELIGIBLE
    patch_resp = client.patch(
        "/api/v1/profiles/me",
        json={"annual_family_income": "150000.00"},
        headers=headers,
    )
    assert patch_resp.status_code == 200

    # Also verify mocked LLM explanation integration works cleanly
    from app.main import app as fastapi_app

    fastapi_app.dependency_overrides[eligibility_api._get_eligibility_service] = lambda: EligibilityService(
        db=db_session,
        scheme_repo=SchemeRepository(db_session),
        rule_repo=EligibilityRuleRepository(db_session),
        assessment_repo=EligibilityAssessmentRepository(db_session),
        llm_service=LLMService(client_override=FakeEligibilityLLM()),
    )
    try:
        refresh_resp = client.post(
            f"/api/v1/eligibility/assessments/{first_report['id']}/refresh",
            headers=headers,
        )
        assert refresh_resp.status_code == 201
        refreshed = refresh_resp.json()
        assert refreshed["overall_result"] == "POTENTIALLY_ELIGIBLE"
        assert "Telangana" in refreshed["simple_explanation"]
    finally:
        fastapi_app.dependency_overrides.pop(eligibility_api._get_eligibility_service, None)

    # 3. Assessment history contains both evaluations
    history_resp = client.get("/api/v1/eligibility/assessments")
    assert history_resp.status_code == 200
    history = history_resp.json()
    assert len(history) == 2

    get_one_resp = client.get(f"/api/v1/eligibility/assessments/{refreshed['id']}")
    assert get_one_resp.status_code == 200
    assert get_one_resp.json()["overall_result"] == "POTENTIALLY_ELIGIBLE"

    # 4. Cross-user isolation: another user cannot view or refresh Citizen A's assessment
    headers_b = create_logged_in_user(
        client,
        email="citizen.other@example.com",
        mobile="9123400009",
        full_name="Other Citizen",
    )
    assert client.get(f"/api/v1/eligibility/assessments/{refreshed['id']}").status_code == 404
    assert (
        client.post(
            f"/api/v1/eligibility/assessments/{refreshed['id']}/refresh",
            headers=headers_b,
        ).status_code
        == 404
    )
    assert client.get("/api/v1/eligibility/assessments").json() == []


def test_admin_eligibility_rules_crud_versioning_and_rbac(
    client: TestClient,
    db_session,
) -> None:
    seed_schemes_for_tests(db_session)
    pm_kisan = SchemeRepository(db_session).get_by_code("CENTRAL-PM-KISAN")
    assert pm_kisan is not None

    headers = create_logged_in_user(
        client,
        email="admin.rules@example.com",
        mobile="9876599999",
        full_name="Rules Admin",
    )

    rule_payload = {
        "scheme_id": str(pm_kisan.id),
        "criterion_name": "Minimum Farmer Age",
        "criterion_description": "Applicant must be an adult farmer.",
        "criterion_category": "age",
        "profile_field": "personal.age",
        "operator": "GREATER_THAN_OR_EQUAL",
        "expected_value": 18,
        "is_mandatory": True,
        "condition_group": "age_group",
        "logical_operator": "AND",
        "official_source_url": "https://pmkisan.gov.in/",
        "verification_status": "needs_review",
    }

    # Regular user forbidden
    assert client.post("/api/v1/admin/eligibility-rules/", json=rule_payload, headers=headers).status_code == 403

    # Elevate to admin
    user = db_session.scalar(select(User).where(User.email == "admin.rules@example.com"))
    assert user is not None
    user.role = UserRole.ADMIN.value
    db_session.commit()

    create_rule_resp = client.post("/api/v1/admin/eligibility-rules/", json=rule_payload, headers=headers)
    assert create_rule_resp.status_code == 201
    created_rule = create_rule_resp.json()
    assert created_rule["rule_version"] == 1
    assert created_rule["verification_status"] == "needs_review"

    # Update increments rule_version
    update_resp = client.put(
        f"/api/v1/admin/eligibility-rules/{created_rule['id']}",
        json={"expected_value": 21},
        headers=headers,
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["rule_version"] == 2
    assert update_resp.json()["expected_value"] == 21

    # Verify rule endpoint marks verified
    verify_resp = client.post(
        f"/api/v1/admin/eligibility-rules/{created_rule['id']}/verify",
        headers=headers,
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["verification_status"] == "verified"
    assert verify_resp.json()["last_verified_at"] is not None

    list_resp = client.get(f"/api/v1/admin/eligibility-rules/{pm_kisan.id}")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1

    del_resp = client.delete(
        f"/api/v1/admin/eligibility-rules/{created_rule['id']}",
        headers=headers,
    )
    assert del_resp.status_code == 200
