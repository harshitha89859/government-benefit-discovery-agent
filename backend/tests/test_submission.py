from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.permissions import UserRole
from app.rag.seed_application_forms import seed_verified_application_forms
from app.rag.seed_document_requirements import seed_verified_document_requirements
from app.repositories.scheme_repository import SchemeRepository
from app.repositories.user_repository import UserRepository
from app.services.file_storage_service import LocalPrivateFileStorage
from tests.test_auth import login_sample_user
from tests.test_profiles import auth_headers_for_session, create_logged_in_user
from tests.test_scheme_retrieval import seed_schemes_for_tests

SYNTHETIC_PDF = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF"


def _patch_storage(monkeypatch, tmp_path: Path) -> Path:
    storage_dir = tmp_path / "private_docs_sub"
    storage_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        "app.api.v1.documents.get_file_storage_service",
        lambda: LocalPrivateFileStorage(base_directory=str(storage_dir)),
    )
    monkeypatch.setattr(
        "app.api.v1.document_verification.get_file_storage_service",
        lambda: LocalPrivateFileStorage(base_directory=str(storage_dir)),
    )
    monkeypatch.setattr(
        "app.api.v1.submission.get_file_storage_service",
        lambda: LocalPrivateFileStorage(base_directory=str(storage_dir)),
    )
    return storage_dir


def _complete_and_confirm_pm_kisan(client: TestClient, headers: dict[str, str], scheme_id: str) -> str:
    app_id = client.post(
        f"/api/v1/applications/schemes/{scheme_id}/start",
        json={"reuse_existing_draft": False},
        headers=headers,
    ).json()["id"]
    confirm_resp = client.post(
        f"/api/v1/applications/{app_id}/confirm",
        json={
            "acknowledge_responsibility": True,
            "field_values": {
                "date_of_birth": "1985-08-15",
                "state": "Telangana",
                "district": "Warangal",
                "pincode": "506002",
                "residential_address": "Village Sample",
                "occupation_category": "farmer",
                "land_ownership_type": "Single Landholder",
                "pattadar_passbook_number": "PAT-112233",
                "cultivable_land_acres": 2.5,
                "dbt_bank_aadhaar_seeded": True,
            },
        },
        headers=headers,
    )
    assert confirm_resp.status_code == 200
    return app_id


def test_submission_endpoints_require_authentication(client: TestClient) -> None:
    fake_id = "00000000-0000-0000-0000-000000000001"
    assert client.get("/api/v1/submission/ready-applications").status_code == 401
    assert client.get(f"/api/v1/submission/{fake_id}/readiness").status_code == 401
    assert client.get(f"/api/v1/submission/{fake_id}/portal").status_code == 401
    assert client.post(f"/api/v1/submission/{fake_id}/record", json={}).status_code == 401
    assert client.get(f"/api/v1/submission/{fake_id}/record").status_code == 401
    assert client.put(f"/api/v1/submission/{fake_id}/record", json={}).status_code == 401


def test_readiness_progression_incomplete_missing_docs_pending_verification_and_ready(
    client: TestClient,
    db_session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage(monkeypatch, tmp_path)
    seed_schemes_for_tests(db_session)
    seed_verified_document_requirements(db_session)
    seed_verified_application_forms(db_session)

    pm_kisan = SchemeRepository(db_session).get_by_code("CENTRAL-PM-KISAN")
    assert pm_kisan is not None

    headers = create_logged_in_user(client, email="sub_ready@example.gov", mobile="9876545001")

    # 1. Incomplete Module 7 draft -> INCOMPLETE_APPLICATION
    draft_id = client.post(
        f"/api/v1/applications/schemes/{pm_kisan.id}/start",
        headers=headers,
    ).json()["id"]
    r1 = client.get(f"/api/v1/submission/{draft_id}/readiness").json()
    assert r1["readiness_status"] == "INCOMPLETE_APPLICATION"
    assert r1["can_proceed_to_portal"] is False
    assert len(r1["missing_required_fields"]) > 0

    # 2. Confirm Module 7 draft without docs -> MISSING_REQUIRED_DOCUMENTS
    app_id = _complete_and_confirm_pm_kisan(client, headers, str(pm_kisan.id))
    r2 = client.get(f"/api/v1/submission/{app_id}/readiness").json()
    assert r2["readiness_status"] == "MISSING_REQUIRED_DOCUMENTS"
    assert r2["mandatory_docs_missing"] == 3
    assert r2["can_proceed_to_portal"] is False

    # 3. Upload all 3 mandatory PM-KISAN documents -> PENDING_DOCUMENT_VERIFICATION
    doc_ids = []
    for dtype, title in [
        ("aadhaar_card", "Aadhaar Card"),
        ("land_ownership_document", "Pattadar Passbook"),
        ("bank_passbook", "Bank Passbook"),
    ]:
        up = client.post(
            "/api/v1/documents/upload",
            data={"document_type": dtype, "document_title": title},
            files={"file": (f"{dtype}.pdf", SYNTHETIC_PDF, "application/pdf")},
            headers=headers,
        )
        assert up.status_code == 201
        doc_ids.append(up.json()["id"])

    r3 = client.get(f"/api/v1/submission/{app_id}/readiness").json()
    assert r3["readiness_status"] == "PENDING_DOCUMENT_VERIFICATION"
    assert r3["mandatory_docs_missing"] == 0
    assert r3["can_proceed_to_portal"] is True

    # 4. Admin verifies all 3 docs -> READY_FOR_SUBMISSION
    create_logged_in_user(client, email="admin_sub@example.gov", mobile="9876545099")
    admin = UserRepository(db_session).get_by_email("admin_sub@example.gov")
    admin.role = UserRole.ADMIN.value
    db_session.commit()
    admin_headers = auth_headers_for_session(client)
    for did in doc_ids:
        assert (
            client.post(
                f"/api/v1/admin/documents/{did}/approve",
                json={"reviewer_notes": "Approved"},
                headers=admin_headers,
            ).status_code
            == 200
        )

    login_sample_user(client, email="sub_ready@example.gov")
    r4 = client.get(f"/api/v1/submission/{app_id}/readiness").json()
    assert r4["readiness_status"] == "READY_FOR_SUBMISSION"
    assert r4["mandatory_docs_verified"] == 3
    assert r4["can_proceed_to_portal"] is True


def test_official_portal_details_unavailable_handling_and_admin_update(
    client: TestClient,
    db_session,
) -> None:
    seed_schemes_for_tests(db_session)
    seed_verified_application_forms(db_session)
    pm_kisan = SchemeRepository(db_session).get_by_code("CENTRAL-PM-KISAN")
    assert pm_kisan is not None

    headers = create_logged_in_user(client, email="portal_user@example.gov", mobile="9876545002")
    app_id = _complete_and_confirm_pm_kisan(client, headers, str(pm_kisan.id))

    portal = client.get(f"/api/v1/submission/{app_id}/portal").json()
    assert portal["portal_available"] is True
    assert portal["portal_url"] == "https://pmkisan.gov.in/"
    assert "pmkisan.gov.in" in portal["portal_name"]

    # Non-admin blocked from updating portal info
    assert (
        client.put(
            f"/api/v1/submission/admin/schemes/{pm_kisan.id}/portal",
            json={"official_url": "https://pmkisan.gov.in/"},
            headers=headers,
        ).status_code
        == 403
    )

    # Clear official_url in DB -> verify safe unavailable message without guessing
    pm_kisan.official_url = ""
    db_session.commit()
    unavailable = client.get(f"/api/v1/submission/{app_id}/portal").json()
    assert unavailable["portal_available"] is False
    assert unavailable["portal_url"] is None
    assert "unavailable" in unavailable["unavailable_message"].lower()

    # Admin restores verified portal URL
    create_logged_in_user(client, email="admin_portal@example.gov", mobile="9876545098")
    admin = UserRepository(db_session).get_by_email("admin_portal@example.gov")
    admin.role = UserRole.ADMIN.value
    db_session.commit()
    admin_headers = auth_headers_for_session(client)

    upd = client.put(
        f"/api/v1/submission/admin/schemes/{pm_kisan.id}/portal",
        json={
            "official_url": "https://pmkisan.gov.in/",
            "application_procedure": "Apply via official PM-KISAN portal.",
        },
        headers=admin_headers,
    )
    assert upd.status_code == 200


def test_record_submission_receipt_update_module9_bridge_and_isolation(
    client: TestClient,
    db_session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    storage_dir = _patch_storage(monkeypatch, tmp_path)
    seed_schemes_for_tests(db_session)
    seed_verified_document_requirements(db_session)
    seed_verified_application_forms(db_session)
    pm_kisan = SchemeRepository(db_session).get_by_code("CENTRAL-PM-KISAN")
    assert pm_kisan is not None

    headers_a = create_logged_in_user(client, email="sub_a@example.gov", mobile="9876545003")

    # Unconfirmed draft cannot be recorded as submitted
    draft_id = client.post(
        f"/api/v1/applications/schemes/{pm_kisan.id}/start",
        headers=headers_a,
    ).json()["id"]
    fail_unconfirmed = client.post(
        f"/api/v1/submission/{draft_id}/record",
        json={
            "reference_number": "PMK-12345",
            "submission_date": date.today().isoformat(),
            "portal_name": "PM-KISAN Portal",
        },
        headers=headers_a,
    )
    assert fail_unconfirmed.status_code == 422

    # Confirmed application proceeds to record submission
    app_id = _complete_and_confirm_pm_kisan(client, headers_a, str(pm_kisan.id))

    # Future date rejected
    future_date = (datetime.now(timezone.utc) + timedelta(days=3)).date().isoformat()
    assert (
        client.post(
            f"/api/v1/submission/{app_id}/record",
            json={
                "reference_number": "PMK-12345",
                "submission_date": future_date,
                "portal_name": "PM-KISAN Portal",
            },
            headers=headers_a,
        ).status_code
        == 422
    )

    # Record submission with multipart acknowledgement PDF receipt stored in Module 5 private vault
    rec_resp = client.post(
        f"/api/v1/submission/{app_id}/record",
        data={
            "reference_number": "PMK-2026-889900",
            "submission_date": date.today().isoformat(),
            "portal_name": "Official PM-KISAN Portal",
            "submission_notes": "Submitted via official portal with Aadhaar e-KYC.",
        },
        files={"acknowledgement_file": ("receipt.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=headers_a,
    )
    assert rec_resp.status_code == 201
    rec = rec_resp.json()
    assert rec["reference_number"] == "PMK-2026-889900"
    assert rec["confirmation_source"] == "CITIZEN_REPORTED"
    assert rec["confirmation_label"] == "Citizen-Reported Submission"
    assert rec["acknowledgement_file_id"] is not None
    assert len(list(storage_dir.rglob("*"))) >= 1

    # Verify receipt is downloadable via Module 5 private download endpoint
    dl = client.get(f"/api/v1/documents/{rec['acknowledgement_file_id']}/download")
    assert dl.status_code == 200
    assert dl.content == SYNTHETIC_PDF

    # Verify Module 9 tracking record & notification were automatically populated
    track_detail = client.get(f"/api/v1/tracking/applications/{app_id}").json()
    assert track_detail["tracking_reference"] == "PMK-2026-889900"
    assert track_detail["current_status"] == "SUBMITTED"
    assert track_detail["verification_status"] == "CITIZEN_REPORTED"

    # Update recorded submission details
    upd_resp = client.put(
        f"/api/v1/submission/{app_id}/record",
        json={
            "reference_number": "PMK-2026-889901",
            "submission_date": date.today().isoformat(),
            "portal_name": "Official PM-KISAN Portal",
            "submission_notes": "Corrected reference digit.",
        },
        headers=headers_a,
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["reference_number"] == "PMK-2026-889901"
    assert client.get(f"/api/v1/tracking/applications/{app_id}").json()["tracking_reference"] == "PMK-2026-889901"

    # Cross-user isolation check
    headers_b = create_logged_in_user(client, email="sub_b@example.gov", mobile="9876545004")
    assert client.get(f"/api/v1/submission/{app_id}/readiness", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/submission/{app_id}/portal", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/submission/{app_id}/record", headers=headers_b).status_code == 404
    assert (
        client.put(
            f"/api/v1/submission/{app_id}/record",
            json={
                "reference_number": "HIJACK-1",
                "submission_date": date.today().isoformat(),
                "portal_name": "Fake",
            },
            headers=headers_b,
        ).status_code
        == 404
    )
