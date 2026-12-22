from fastapi.testclient import TestClient

from tests.test_profiles import VALID_PROFILE_PAYLOAD, create_logged_in_user


def test_family_endpoints_require_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/profiles/me/family").status_code == 401
    assert (
        client.post(
            "/api/v1/profiles/me/family",
            json={"relationship": "mother", "name": "Lakshmi Devi", "dependency_status": True},
        ).status_code
        == 401
    )


def test_add_list_update_and_delete_family_members(client: TestClient) -> None:
    headers = create_logged_in_user(client)
    assert client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers).status_code == 201

    # Add first member with declared income
    add_father = client.post(
        "/api/v1/profiles/me/family",
        json={
            "relationship": "father",
            "name": "Ramesh Sharma",
            "age": 56,
            "occupation": "Retired Clerk",
            "income": "240000.00",
            "dependency_status": False,
        },
        headers=headers,
    )
    assert add_father.status_code == 201
    father_id = add_father.json()["id"]

    # Add second member without income -> total aggregate should stay None (insufficient info)
    add_mother = client.post(
        "/api/v1/profiles/me/family",
        json={
            "relationship": "mother",
            "name": "Sunita Sharma",
            "date_of_birth": "1972-04-10",
            "occupation": "Homemaker",
            "dependency_status": True,
        },
        headers=headers,
    )
    assert add_mother.status_code == 201
    mother = add_mother.json()
    assert mother["age"] is not None and mother["age"] >= 50

    list_resp = client.get("/api/v1/profiles/me/family")
    assert list_resp.status_code == 200
    listed = list_resp.json()
    assert listed["member_count"] == 2
    assert listed["dependent_count"] == 1
    assert listed["declared_members_income_total"] is None

    # Update mother's income -> now all members have income disclosed, total becomes 240000 + 60000 = 300000
    update_mother = client.put(
        f"/api/v1/profiles/me/family/{mother['id']}",
        json={"income": "60000.00", "occupation": "Tailoring"},
        headers=headers,
    )
    assert update_mother.status_code == 200
    assert update_mother.json()["occupation"] == "Tailoring"

    list_after_update = client.get("/api/v1/profiles/me/family").json()
    assert float(list_after_update["declared_members_income_total"]) == 300000.0

    # Delete father record
    del_resp = client.delete(f"/api/v1/profiles/me/family/{father_id}", headers=headers)
    assert del_resp.status_code == 200

    list_after_del = client.get("/api/v1/profiles/me/family").json()
    assert list_after_del["member_count"] == 1


def test_negative_family_income_rejected(client: TestClient) -> None:
    headers = create_logged_in_user(client)
    client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers)

    resp = client.post(
        "/api/v1/profiles/me/family",
        json={
            "relationship": "brother",
            "name": "Kiran Sharma",
            "income": "-100",
            "dependency_status": False,
        },
        headers=headers,
    )
    assert resp.status_code == 422


def test_cross_user_family_access_prevented(client: TestClient) -> None:
    headers_a = create_logged_in_user(
        client,
        email="owner.a@example.com",
        mobile="9876500001",
        full_name="Owner Alpha",
    )
    client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers_a)
    member_resp = client.post(
        "/api/v1/profiles/me/family",
        json={"relationship": "spouse", "name": "Ananya", "dependency_status": False},
        headers=headers_a,
    )
    assert member_resp.status_code == 201
    member_id = member_resp.json()["id"]

    # Switch session to User B
    headers_b = create_logged_in_user(
        client,
        email="other.b@example.com",
        mobile="9876500002",
        full_name="Other Beta",
    )
    client.post("/api/v1/profiles/", json=VALID_PROFILE_PAYLOAD, headers=headers_b)

    # User B must not be able to update or delete User A's family member
    put_other = client.put(
        f"/api/v1/profiles/me/family/{member_id}",
        json={"name": "Hacked Name"},
        headers=headers_b,
    )
    assert put_other.status_code == 404

    del_other = client.delete(
        f"/api/v1/profiles/me/family/{member_id}",
        headers=headers_b,
    )
    assert del_other.status_code == 404
