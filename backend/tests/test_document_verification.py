from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.permissions import UserRole
from app.models.user import User
from app.rag.seed_document_requirements import seed_verified_document_requirements
from app.repositories.scheme_repository import SchemeRepository
from tests.test_documents import SYNTHETIC_PDF, _patch_storage_dir
from tests.test_profiles import create_logged_in_user
from tests.test_scheme_retrieval import seed_schemes_for_tests


def test_admin_verification_approve_reject_and_completion_update(
    client: TestClient,
    db_session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage_dir(monkeypatch, tmp_path)
    seed_schemes_for_tests(db_session)
    seed_verified_document_requirements(db_session)

    # Sukanya Samriddhi has 2 mandatory requirements (Birth Certificate, Identity/Aadhaar)
    ssy = SchemeRepository(db_session).get_by_code("CENTRAL-SUKANYA-SAMRIDDHI")
    assert ssy is not None

    # 1. Citizen uploads 2 documents
    citizen_headers = create_logged_in_user(
        client,
        email="citizen.verify@example.com",
        mobile="9876533333",
        full_name="Citizen Verify",
    )
    doc_birth = client.post(
        "/api/v1/documents/upload",
        data={
            "document_type": "birth_certificate",
            "document_title": "Child Birth Certificate",
            "expiry_date": (date.today() + timedelta(days=365)).isoformat(),
        },
        files={"file": ("birth.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=citizen_headers,
    ).json()

    doc_aadhaar = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "aadhaar_card", "document_title": "Guardian Aadhaar"},
        files={"file": ("aadhaar.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=citizen_headers,
    ).json()

    # Citizen cannot access admin verification endpoints
    assert client.get("/api/v1/admin/documents/pending").status_code == 403
    assert (
        client.post(
            f"/api/v1/admin/documents/{doc_birth['id']}/approve",
            headers=citizen_headers,
        ).status_code
        == 403
    )

    # 2. Switch to Admin reviewer
    admin_headers = create_logged_in_user(
        client,
        email="reviewer.admin@example.com",
        mobile="9876544444",
        full_name="Admin Reviewer",
    )
    admin_user = db_session.scalar(select(User).where(User.email == "reviewer.admin@example.com"))
    assert admin_user is not None
    admin_user.role = UserRole.ADMIN.value
    db_session.commit()

    pending_resp = client.get("/api/v1/admin/documents/pending")
    assert pending_resp.status_code == 200
    assert len(pending_resp.json()) == 2

    # Admin previews private file securely
    preview_resp = client.get(f"/api/v1/admin/documents/{doc_birth['id']}/download")
    assert preview_resp.status_code == 200
    assert preview_resp.content == SYNTHETIC_PDF

    # Admin approves birth certificate
    approve_resp = client.post(
        f"/api/v1/admin/documents/{doc_birth['id']}/approve",
        json={"reviewer_notes": "Clear official seal verified."},
        headers=admin_headers,
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "verified"

    # Admin rejects Aadhaar with reason
    reject_resp = client.post(
        f"/api/v1/admin/documents/{doc_aadhaar['id']}/reject",
        json={
            "rejection_reason": "Aadhaar scan is cropped and unreadable.",
            "reviewer_notes": "Ask citizen to re-upload full page.",
            "needs_replacement": True,
        },
        headers=admin_headers,
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "needs_replacement"
    assert "cropped" in reject_resp.json()["latest_rejection_reason"].lower()

    # Audit history recorded
    hist_resp = client.get(f"/api/v1/admin/documents/{doc_aadhaar['id']}/history")
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()) == 1
    assert hist_resp.json()[0]["verification_status"] == "needs_replacement"

    # 3. Switch back to Citizen and check scheme completion (1 of 2 mandatory verified -> 50%)
    client.post(
        "/api/v1/auth/login",
        json={"email": "citizen.verify@example.com", "password": "Citizen@123"},
    )
    comp_resp = client.get(f"/api/v1/schemes/{ssy.id}/documents/completion").json()
    assert comp_resp["mandatory_total"] == 2
    assert comp_resp["mandatory_verified"] == 1
    assert comp_resp["completion_percentage"] == 50
