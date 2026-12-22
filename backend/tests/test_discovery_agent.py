import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.agents.llm_client import LLMService
from app.agents.nodes.reflection import make_reflection_node
from app.agents.state import DiscoveryAgentState
from app.agents.tools.profile_tools import get_citizen_profile
from app.api.v1 import discovery as discovery_api
from app.core.config import Settings
from app.repositories.discovery_repository import DiscoveryRepository
from app.services.discovery_service import DiscoveryService
from tests.test_profiles import VALID_PROFILE_PAYLOAD, create_logged_in_user
from tests.test_scheme_retrieval import seed_schemes_for_tests


class FakeChatModel:
    """Deterministic mocked LLM for testing grounded agent responses without paid API calls."""

    def __init__(self, payload_dict: dict) -> None:
        self.payload = payload_dict

    def invoke(self, messages):
        return SimpleNamespace(content=json.dumps(self.payload))


def test_discovery_endpoints_require_authentication(client: TestClient) -> None:
    assert client.post("/api/v1/agents/discover", json={}).status_code == 401
    assert (
        client.post(
            "/api/v1/agents/discover/search",
            json={"query": "student scholarship in Telangana"},
        ).status_code
        == 401
    )


def test_end_to_end_discovery_workflow_with_profile_and_mock_llm(
    client: TestClient,
    db_session,
) -> None:
    store = seed_schemes_for_tests(db_session)
    headers = create_logged_in_user(client)

    # Create Module 2 student profile in Telangana
    student_profile = {
        **VALID_PROFILE_PAYLOAD,
        "state": "Telangana",
        "district": "Hyderabad",
        "highest_qualification": "undergraduate",
        "current_education_status": "currently_enrolled",
        "currently_studying": True,
        "completion_year": 2027,
        "occupation_category": "student",
        "occupation": "Undergraduate Student",
        "employment_status": "student",
    }
    assert client.post("/api/v1/profiles/", json=student_profile, headers=headers).status_code == 201

    mock_llm = LLMService(
        client_override=FakeChatModel(
            {
                "why_recommended": "Matches your Telangana location and undergraduate student profile.",
                "confirmed_facts": [
                    "Supports post-matric and undergraduate students.",
                    "Requires official portal application and verification.",
                ],
                "verification_notes": [
                    "Confirm category-specific income limits on the official portal."
                ],
                "detected_categories": ["Education"],
                "target_state": "Telangana",
                "benefit_types": ["scholarship"],
                "search_query": "Telangana undergraduate education scholarship",
            }
        )
    )

    def override_discovery_service():
        return DiscoveryService(
            db_session,
            DiscoveryRepository(db_session),
            vector_store=store,
            llm_service=mock_llm,
        )

    from app.main import app as fastapi_app

    fastapi_app.dependency_overrides[discovery_api._get_discovery_service] = override_discovery_service
    try:
        search_resp = client.post(
            "/api/v1/agents/discover/search",
            json={
                "query": "I am an undergraduate student from Telangana. Show me government education assistance schemes.",
                "categories": ["Education"],
                "state": "Telangana",
                "top_k": 5,
            },
            headers=headers,
        )
        assert search_resp.status_code == 200
        data = search_resp.json()
        assert data["has_citizen_profile"] is True
        assert len(data["recommendations"]) >= 1
        assert "Telangana ePASS" in data["recommendations"][0]["scheme_name"]
        assert data["recommendations"][0]["official_url"].startswith("https://")
        assert len(data["agent_stages"]) >= 5

        session_id = data["session_id"]
        get_session_resp = client.get(f"/api/v1/agents/discover/{session_id}")
        assert get_session_resp.status_code == 200
        assert get_session_resp.json()["session_id"] == session_id

        # Another citizen must NOT be able to view this discovery session
        create_logged_in_user(
            client,
            email="other.citizen@example.com",
            mobile="9111122222",
            full_name="Other Citizen",
        )
        cross_resp = client.get(f"/api/v1/agents/discover/{session_id}")
        assert cross_resp.status_code == 404
    finally:
        fastapi_app.dependency_overrides.pop(discovery_api._get_discovery_service, None)


def test_discovery_works_with_missing_profile_and_missing_llm_credentials(
    client: TestClient,
    db_session,
) -> None:
    store = seed_schemes_for_tests(db_session)
    headers = create_logged_in_user(client)

    # No LLM_API_KEY configured -> deterministic grounded fallback must succeed cleanly
    unconfigured_llm = LLMService(settings=Settings(LLM_API_KEY=""))

    def override_discovery_service():
        return DiscoveryService(
            db_session,
            DiscoveryRepository(db_session),
            vector_store=store,
            llm_service=unconfigured_llm,
        )

    from app.main import app as fastapi_app

    fastapi_app.dependency_overrides[discovery_api._get_discovery_service] = override_discovery_service
    try:
        resp = client.post(
            "/api/v1/agents/discover",
            json={"query": "farmer support scheme", "top_k": 4},
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["has_citizen_profile"] is False
        assert len(data["missing_profile_fields"]) > 0
        assert len(data["recommendations"]) >= 1
        assert any("PM-KISAN" in r["scheme_name"] for r in data["recommendations"])
    finally:
        fastapi_app.dependency_overrides.pop(discovery_api._get_discovery_service, None)


def test_reflection_removes_unsupported_claims_and_unverified_sources() -> None:
    reflection_node = make_reflection_node()
    state: DiscoveryAgentState = {
        "retrieval_attempts": 1,
        "max_retrieval_attempts": 2,
        "agent_stages": [],
        "recommendations": [
            {
                "scheme_id": "s1",
                "scheme_name": "Valid Official Scheme",
                "official_url": "https://www.myscheme.gov.in/schemes/pmkisan",
                "source_url": "https://pmkisan.gov.in/",
                "verification_status": "verified",
                "why_recommended": "This scheme gives guaranteed approval and 100% eligible status.",
                "confirmed_facts": ["Provides Rs 6000 per year."],
            },
            {
                "scheme_id": "s2",
                "scheme_name": "Fake Unverified Blog Scheme",
                "official_url": "https://random-fake-site.example.com/scheme",
                "source_url": "https://random-fake-site.example.com/scheme",
                "verification_status": "unverified",
                "why_recommended": "Fake benefits",
                "confirmed_facts": [],
            },
        ],
    }

    result = reflection_node(state)
    assert result["reflection_passed"] is True
    assert len(result["recommendations"]) == 1
    cleaned_rec = result["recommendations"][0]
    assert "guaranteed approval" not in cleaned_rec["why_recommended"].lower()
    assert "100% eligible" not in cleaned_rec["why_recommended"].lower()
    assert len(result["reflection_notes"]) >= 2


def test_profile_tool_strips_pii_for_agent_context(client: TestClient, db_session) -> None:
    headers = create_logged_in_user(
        client,
        email="private.citizen@example.com",
        mobile="9876543210",
        full_name="Private Citizen Name",
    )
    create_resp = client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers)
    assert create_resp.status_code == 201
    from uuid import UUID

    user_id = UUID(create_resp.json()["user_id"])
    output = get_citizen_profile(db_session, user_id)
    serialized = json.dumps(output.citizen_context)
    assert "Private Citizen Name" not in serialized
    assert "private.citizen@example.com" not in serialized
    assert "9876543210" not in serialized
    assert output.citizen_context["state"] == "Telangana"


def test_discovery_timeout_returns_safe_504(
    client: TestClient,
    db_session,
    monkeypatch,
) -> None:
    headers = create_logged_in_user(client)

    def raise_timeout(**kwargs):
        raise TimeoutError("Agent exceeded timeout")

    monkeypatch.setattr("app.services.discovery_service.run_discovery_workflow", raise_timeout)
    resp = client.post(
        "/api/v1/agents/discover",
        json={"query": "student scholarship"},
        headers=headers,
    )
    assert resp.status_code == 504
    assert "timed out" in resp.json()["error"]["message"].lower()
