from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.permissions import UserRole
from app.rag.seed_application_forms import seed_verified_application_forms
from app.rag.seed_document_requirements import seed_verified_document_requirements
from app.repositories.scheme_repository import SchemeRepository
from app.repositories.user_repository import UserRepository
from app.services.file_storage_service import LocalPrivateFileStorage
from app.services.official_tracking_client import OfficialStatusPayload
from tests.test_auth import login_sample_user
from tests.test_profiles import auth_headers_for_session, create_logged_in_user
from tests.test_scheme_retrieval import seed_schemes_for_tests

SYNTHETIC_PDF = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF"


def _patch_storage(monkeypatch, tmp_path: Path) -> Path:
    storage_dir = tmp_path / "private_docs_track"
    storage_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        "app.api.v1.documents.get_file_storage_service",
        lambda: LocalPrivateFileStorage(base_directory=str(storage_dir)),
    )
    monkeypatch.setattr(
        "app.api.v1.document_verification.get_file_storage_service",
        lambda: LocalPrivateFileStorage(base_directory=str(storage_dir)),
    )
    return storage_dir


def _setup_prepared_application(client: TestClient, db_session, *, email: str, mobile: str):
    seed_schemes_for_tests(db_session)
    seed_verified_document_requirements(db_session)
    seed_verified_application_forms(db_session)
    pm_kisan = SchemeRepository(db_session).get_by_code("CENTRAL-PM-KISAN")
    assert pm_kisan is not None

    headers = create_logged_in_user(client, email=email, mobile=mobile, full_name="Kiran Citizen")
    app_data = client.post(
        f"/api/v1/applications/schemes/{pm_kisan.id}/start",
        json={"reuse_existing_draft": False},
        headers=headers,
    ).json()
    return headers, pm_kisan, app_data["id"]


def test_tracking_and_notification_endpoints_require_authentication(client: TestClient) -> None:
    fake_id = "00000000-0000-0000-0000-000000000001"
    assert client.get("/api/v1/tracking/applications").status_code == 401
    assert client.post(f"/api/v1/tracking/applications/{fake_id}/start", json={"tracking_reference": "REF-1"}).status_code == 401
    assert client.get(f"/api/v1/tracking/applications/{fake_id}").status_code == 401
    assert client.get(f"/api/v1/tracking/applications/{fake_id}/timeline").status_code == 401
    assert client.get(f"/api/v1/tracking/applications/{fake_id}/status").status_code == 401
    assert client.post(f"/api/v1/tracking/applications/{fake_id}/manual-update", json={"new_status": "UNDER_REVIEW", "description": "Checked"}).status_code == 401
    assert client.post(f"/api/v1/tracking/applications/{fake_id}/sync").status_code == 401
    assert client.get("/api/v1/notifications").status_code == 401
    assert client.get("/api/v1/notifications/unread-count").status_code == 401
    assert client.put(f"/api/v1/notifications/{fake_id}/read").status_code == 401
    assert client.put("/api/v1/notifications/mark-all-read").status_code == 401
    assert client.get("/api/v1/admin/tracking/applications").status_code == 401


def test_start_tracking_filter_search_and_timeline(
    client: TestClient,
    db_session,
) -> None:
    headers, _scheme, app_id = _setup_prepared_application(
        client,
        db_session,
        email="track_citizen@example.gov",
        mobile="9876540001",
    )

    # Empty dashboard initially
    empty_res = client.get("/api/v1/tracking/applications").json()
    assert empty_res["total"] == 0

    # Start tracking with synthetic reference number
    start_resp = client.post(
        f"/api/v1/tracking/applications/{app_id}/start",
        json={
            "tracking_reference": "PMK-2026-REF100",
            "status_description": "Recorded portal submission reference.",
        },
        headers=headers,
    )
    assert start_resp.status_code == 201
    tracked = start_resp.json()
    assert tracked["tracking_reference"] == "PMK-2026-REF100"
    assert tracked["current_status"] == "SUBMITTED"
    assert tracked["verification_status"] == "CITIZEN_REPORTED"

    # Dashboard filtering and search
    assert client.get("/api/v1/tracking/applications?status=ACTIVE").json()["total"] == 1
    assert client.get("/api/v1/tracking/applications?status=APPROVED").json()["total"] == 0
    assert client.get("/api/v1/tracking/applications?search=REF100").json()["total"] == 1
    assert client.get("/api/v1/tracking/applications?search=PM-KISAN").json()["total"] == 1
    assert client.get("/api/v1/tracking/applications?search=NONEXISTENT").json()["total"] == 0

    # Status snapshot & chronological timeline
    snap = client.get(f"/api/v1/tracking/applications/{app_id}/status").json()
    assert snap["current_status"] == "SUBMITTED"

    timeline = client.get(f"/api/v1/tracking/applications/{app_id}/timeline").json()
    assert len(timeline["entries"]) == 1
    assert timeline["entries"][0]["new_status"] == "SUBMITTED"


def test_manual_update_admin_verification_transitions_and_additional_info(
    client: TestClient,
    db_session,
) -> None:
    headers_citizen, _scheme, app_id = _setup_prepared_application(
        client,
        db_session,
        email="workflow_citizen@example.gov",
        mobile="9876540002",
    )
    client.post(
        f"/api/v1/tracking/applications/{app_id}/start",
        json={"tracking_reference": "PMK-2026-REF200"},
        headers=headers_citizen,
    )

    # Future update date rejected
    future_iso = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    bad_date = client.post(
        f"/api/v1/tracking/applications/{app_id}/manual-update",
        json={"new_status": "UNDER_REVIEW", "update_date": future_iso, "description": "Future test"},
        headers=headers_citizen,
    )
    assert bad_date.status_code == 422

    # Citizen manual update ALWAYS stays CITIZEN_REPORTED
    manual = client.post(
        f"/api/v1/tracking/applications/{app_id}/manual-update",
        json={
            "new_status": "UNDER_REVIEW",
            "description": "Portal shows Under District Officer Review.",
        },
        headers=headers_citizen,
    )
    assert manual.status_code == 200
    assert manual.json()["current_status"] == "UNDER_REVIEW"
    assert manual.json()["verification_status"] == "CITIZEN_REPORTED"
    assert manual.json()["tracking_source"] == "CITIZEN_REPORTED"

    # Citizen CANNOT access admin tracking endpoints (403)
    assert client.get("/api/v1/admin/tracking/applications", headers=headers_citizen).status_code == 403
    assert (
        client.post(
            f"/api/v1/admin/tracking/applications/{app_id}/status",
            json={"new_status": "APPROVED", "description": "Self-approve attempt"},
            headers=headers_citizen,
        ).status_code
        == 403
    )

    # Promote an admin user and issue ADMIN_VERIFIED Additional Information Request
    create_logged_in_user(client, email="admin_track@example.gov", mobile="9876540099", full_name="Admin Officer")
    user_repo = UserRepository(db_session)
    admin_user = user_repo.get_by_email("admin_track@example.gov")
    admin_user.role = UserRole.ADMIN.value
    db_session.commit()
    admin_headers = auth_headers_for_session(client)

    req_more = client.post(
        f"/api/v1/admin/tracking/applications/{app_id}/status",
        json={
            "new_status": "ADDITIONAL_INFORMATION_REQUIRED",
            "description": "Clear copy of Pattadar Passbook required.",
            "requested_document": "Landholding / Pattadar Passbook Records",
            "instructions": "Upload legible scan via Module 5 and record completion.",
        },
        headers=admin_headers,
    )
    assert req_more.status_code == 200
    req_body = req_more.json()
    assert req_body["current_status"] == "ADDITIONAL_INFORMATION_REQUIRED"
    assert req_body["verification_status"] == "ADMIN_VERIFIED"
    assert req_body["additional_info_request"]["action_completed"] is False

    # Citizen re-authenticates and records action completed
    login_sample_user(client, email="workflow_citizen@example.gov")
    headers_citizen_fresh = auth_headers_for_session(client)
    action_resp = client.post(
        f"/api/v1/tracking/applications/{app_id}/additional-info-action",
        json={"action_notes": "Uploaded legible Pattadar Passbook in Module 5."},
        headers=headers_citizen_fresh,
    )
    assert action_resp.status_code == 200
    assert action_resp.json()["additional_info_request"]["action_completed"] is True

    # Admin verifies approval -> completed, and blocks invalid COMPLETED -> SUBMITTED revert
    login_sample_user(client, email="admin_track@example.gov")
    admin_headers_fresh = auth_headers_for_session(client)
    assert (
        client.post(
            f"/api/v1/admin/tracking/applications/{app_id}/status",
            json={"new_status": "APPROVED", "description": "Department approved application."},
            headers=admin_headers_fresh,
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/admin/tracking/applications/{app_id}/status",
            json={"new_status": "COMPLETED", "description": "First installment credited."},
            headers=admin_headers_fresh,
        ).status_code
        == 200
    )
    invalid_revert = client.post(
        f"/api/v1/admin/tracking/applications/{app_id}/status",
        json={"new_status": "SUBMITTED", "description": "Invalid revert"},
        headers=admin_headers_fresh,
    )
    assert invalid_revert.status_code == 422


def test_official_sync_graceful_unavailable_and_verified_sync(
    client: TestClient,
    db_session,
    monkeypatch,
) -> None:
    headers, _scheme, app_id = _setup_prepared_application(
        client,
        db_session,
        email="sync_citizen@example.gov",
        mobile="9876540003",
    )
    client.post(
        f"/api/v1/tracking/applications/{app_id}/start",
        json={"tracking_reference": "PMK-SYNC-001"},
        headers=headers,
    )

    # Without official API configured -> safe graceful response, keeps existing status
    unavailable = client.post(f"/api/v1/tracking/applications/{app_id}/sync", headers=headers)
    assert unavailable.status_code == 200
    u_body = unavailable.json()
    assert u_body["synced"] is False
    assert u_body["current_status"] == "SUBMITTED"
    assert u_body["last_checked_at"] is not None

    # With mocked official API response -> updates to OFFICIAL_VERIFIED
    monkeypatch.setattr(
        "app.services.official_tracking_client.OfficialStatusClient.fetch_status",
        lambda self, tracking_reference: OfficialStatusPayload(
            status="UNDER_REVIEW",
            description="Official gateway confirms department scrutiny.",
        ),
    )
    synced = client.post(f"/api/v1/tracking/applications/{app_id}/sync", headers=headers)
    assert synced.status_code == 200
    s_body = synced.json()
    assert s_body["synced"] is True
    assert s_body["current_status"] == "UNDER_REVIEW"
    assert s_body["verification_status"] == "OFFICIAL_VERIFIED"
    assert s_body["last_successful_sync_at"] is not None


def test_notifications_timeline_doc_events_and_cross_user_isolation(
    client: TestClient,
    db_session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage(monkeypatch, tmp_path)
    headers_a, _scheme, app_id = _setup_prepared_application(
        client,
        db_session,
        email="notif_a@example.gov",
        mobile="9876540004",
    )
    client.post(
        f"/api/v1/tracking/applications/{app_id}/start",
        json={"tracking_reference": "PMK-NOTIF-1"},
        headers=headers_a,
    )
    client.post(
        f"/api/v1/tracking/applications/{app_id}/manual-update",
        json={"new_status": "DOCUMENT_VERIFICATION", "description": "Docs under check."},
        headers=headers_a,
    )

    # Upload & Admin-approve Aadhaar (Module 5) -> verify Module 9 timeline includes it!
    doc_id = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "aadhaar_card", "document_title": "Aadhaar Card"},
        files={"file": ("aadhaar.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=headers_a,
    ).json()["id"]

    # Check Citizen A notifications & mark single / mark all read
    notifs = client.get("/api/v1/notifications").json()
    assert notifs["total"] >= 2
    assert notifs["unread_count"] >= 2
    first_notif_id = notifs["items"][0]["id"]

    assert client.put(f"/api/v1/notifications/{first_notif_id}/read", headers=headers_a).json()["is_read"] is True
    assert client.put("/api/v1/notifications/mark-all-read", headers=headers_a).status_code == 200
    assert client.get("/api/v1/notifications/unread-count").json()["unread_count"] == 0

    # Admin approves Aadhaar doc so timeline includes DOCUMENT_VERIFICATION entry
    create_logged_in_user(client, email="admin_doc@example.gov", mobile="9876540098")
    admin = UserRepository(db_session).get_by_email("admin_doc@example.gov")
    admin.role = UserRole.ADMIN.value
    db_session.commit()
    admin_headers = auth_headers_for_session(client)
    assert (
        client.post(
            f"/api/v1/admin/documents/{doc_id}/approve",
            json={"reviewer_notes": "Clear Aadhaar"},
            headers=admin_headers,
        ).status_code
        == 200
    )

    # Citizen B cross-user isolation check (404 on tracking + notifications)
    headers_b = create_logged_in_user(client, email="notif_b@example.gov", mobile="9876540005")
    assert client.get(f"/api/v1/tracking/applications/{app_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/tracking/applications/{app_id}/timeline", headers=headers_b).status_code == 404
    assert (
        client.post(
            f"/api/v1/tracking/applications/{app_id}/manual-update",
            json={"new_status": "APPROVED", "description": "Hijack attempt"},
            headers=headers_b,
        ).status_code
        == 404
    )
    assert client.post(f"/api/v1/tracking/applications/{app_id}/sync", headers=headers_b).status_code == 404
    assert client.put(f"/api/v1/notifications/{first_notif_id}/read", headers=headers_b).status_code == 404

    # Re-login Citizen A and confirm timeline contains both tracking & doc verification events
    login_sample_user(client, email="notif_a@example.gov")
    timeline = client.get(f"/api/v1/tracking/applications/{app_id}/timeline").json()
    sources = {e["update_source"] for e in timeline["entries"]}
    assert "CITIZEN_REPORTED" in sources
    assert "DOCUMENT_VERIFICATION" in sources
