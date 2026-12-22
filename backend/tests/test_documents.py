from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.rag.seed_document_requirements import seed_verified_document_requirements
from app.repositories.scheme_repository import SchemeRepository
from app.services.file_storage_service import LocalPrivateFileStorage
from tests.test_profiles import create_logged_in_user
from tests.test_scheme_retrieval import seed_schemes_for_tests

SYNTHETIC_PDF = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF"
SYNTHETIC_PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"


def _patch_storage_dir(monkeypatch, tmp_path: Path) -> Path:
    storage_dir = tmp_path / "private_docs"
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


def test_document_endpoints_require_authentication(client: TestClient) -> None:
    fake_id = "00000000-0000-0000-0000-000000000001"
    assert client.get("/api/v1/documents/").status_code == 401
    assert client.get(f"/api/v1/documents/{fake_id}").status_code == 401
    assert client.get(f"/api/v1/documents/{fake_id}/download").status_code == 401
    assert client.get(f"/api/v1/schemes/{fake_id}/documents/checklist").status_code == 401


def test_upload_list_update_download_and_delete_document(
    client: TestClient,
    tmp_path: Path,
    monkeypatch,
) -> None:
    storage_dir = _patch_storage_dir(monkeypatch, tmp_path)
    headers = create_logged_in_user(client)

    future_expiry = (date.today() + timedelta(days=180)).isoformat()
    upload_resp = client.post(
        "/api/v1/documents/upload",
        data={
            "document_type": "income_certificate",
            "document_title": "Synthetic Income Certificate",
            "issuing_authority": "MeeSeva Revenue Dept",
            "issue_date": date.today().isoformat(),
            "expiry_date": future_expiry,
            "description": "Synthetic test certificate",
        },
        files={"file": ("income_cert.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=headers,
    )
    assert upload_resp.status_code == 201
    doc = upload_resp.json()
    doc_id = doc["id"]
    assert doc["status"] == "pending_verification"
    assert doc["document_title"] == "Synthetic Income Certificate"
    assert doc["original_filename"] == "income_cert.pdf"

    # Stored privately inside tmp storage with randomized filename
    stored_files = list(storage_dir.rglob("*.pdf"))
    assert len(stored_files) == 1
    assert stored_files[0].name != "income_cert.pdf"

    # List & summary
    list_resp = client.get("/api/v1/documents/")
    assert list_resp.status_code == 200
    assert list_resp.json()["summary"]["total"] == 1
    assert list_resp.json()["summary"]["pending"] == 1

    # Download securely
    dl_resp = client.get(f"/api/v1/documents/{doc_id}/download")
    assert dl_resp.status_code == 200
    assert dl_resp.content == SYNTHETIC_PDF
    assert dl_resp.headers["x-content-type-options"] == "nosniff"

    # Citizen cannot directly mark status=verified
    forbidden_status = client.put(
        f"/api/v1/documents/{doc_id}",
        json={"status": "verified"},
        headers=headers,
    )
    assert forbidden_status.status_code == 403

    # Update metadata via JSON
    update_resp = client.put(
        f"/api/v1/documents/{doc_id}",
        json={"document_title": "Updated Income Certificate"},
        headers=headers,
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["document_title"] == "Updated Income Certificate"

    # Replace file via multipart
    replace_resp = client.put(
        f"/api/v1/documents/{doc_id}",
        data={"document_title": "Replaced PNG Scan"},
        files={"file": ("scan.png", SYNTHETIC_PNG, "image/png")},
        headers=headers,
    )
    assert replace_resp.status_code == 200
    assert replace_resp.json()["mime_type"] == "image/png"

    # Delete removes both record and file
    del_resp = client.delete(f"/api/v1/documents/{doc_id}", headers=headers)
    assert del_resp.status_code == 200
    assert client.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert list(storage_dir.rglob("*.*")) == []


def test_unsupported_mismatched_and_oversized_file_rejected(
    client: TestClient,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage_dir(monkeypatch, tmp_path)
    headers = create_logged_in_user(client)

    # Unsupported extension
    bad_ext = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "other", "document_title": "Script"},
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
        headers=headers,
    )
    assert bad_ext.status_code == 400

    # Fake PDF (extension says .pdf, content is plain text)
    fake_pdf = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "other", "document_title": "Fake PDF"},
        files={"file": ("fake.pdf", b"not actually a pdf file", "application/pdf")},
        headers=headers,
    )
    assert fake_pdf.status_code == 400
    assert "does not match" in fake_pdf.json()["error"]["message"].lower()

    # Oversized file
    monkeypatch.setattr(get_settings(), "MAX_DOCUMENT_FILE_SIZE_BYTES", 50)
    try:
        oversized = client.post(
            "/api/v1/documents/upload",
            data={"document_type": "aadhaar_card", "document_title": "Large PDF"},
            files={"file": ("big.pdf", SYNTHETIC_PDF + b"A" * 100, "application/pdf")},
            headers=headers,
        )
        assert oversized.status_code == 413
    finally:
        monkeypatch.setattr(get_settings(), "MAX_DOCUMENT_FILE_SIZE_BYTES", 5 * 1024 * 1024)


def test_cross_user_document_isolation(
    client: TestClient,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage_dir(monkeypatch, tmp_path)

    headers_a = create_logged_in_user(
        client,
        email="owner.doc@example.com",
        mobile="9876511111",
        full_name="Owner Citizen",
    )
    upload_resp = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "aadhaar_card", "document_title": "Owner Aadhaar"},
        files={"file": ("aadhaar.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=headers_a,
    )
    assert upload_resp.status_code == 201
    doc_id = upload_resp.json()["id"]

    headers_b = create_logged_in_user(
        client,
        email="other.doc@example.com",
        mobile="9876522222",
        full_name="Other Citizen",
    )
    assert client.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert client.get(f"/api/v1/documents/{doc_id}/download").status_code == 404
    assert (
        client.put(
            f"/api/v1/documents/{doc_id}",
            json={"document_title": "Tampered"},
            headers=headers_b,
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/documents/{doc_id}", headers=headers_b).status_code == 404


def test_scheme_checklist_completion_and_expired_document_handling(
    client: TestClient,
    db_session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage_dir(monkeypatch, tmp_path)
    seed_schemes_for_tests(db_session)
    req_count = seed_verified_document_requirements(db_session)
    assert req_count >= 20

    # PM-KISAN has 3 mandatory requirements (Aadhaar, Landholding/Pattadar, Bank Passbook)
    pm_kisan = SchemeRepository(db_session).get_by_code("CENTRAL-PM-KISAN")
    assert pm_kisan is not None

    headers = create_logged_in_user(client)

    # Initially 0% complete
    init_checklist = client.get(f"/api/v1/schemes/{pm_kisan.id}/documents/checklist")
    assert init_checklist.status_code == 200
    body = init_checklist.json()
    assert body["completion"]["mandatory_total"] == 3
    assert body["completion"]["completion_percentage"] == 0
    assert body["completion"]["mandatory_missing"] == 3

    # Upload Aadhaar (valid) + Bank Passbook (expired!)
    up_aadhaar = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "aadhaar_card", "document_title": "Aadhaar Card"},
        files={"file": ("aadhaar.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=headers,
    )
    assert up_aadhaar.status_code == 201

    yesterday = (date.today() - timedelta(days=1)).isoformat()
    up_bank = client.post(
        "/api/v1/documents/upload",
        data={
            "document_type": "bank_passbook",
            "document_title": "Expired Bank Passbook",
            "expiry_date": yesterday,
        },
        files={"file": ("bank.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=headers,
    )
    assert up_bank.status_code == 201
    assert up_bank.json()["status"] == "expired"
    assert up_bank.json()["is_expired"] is True

    # Uploaded count is 2, but verified count & mandatory completion is STILL 0% because Aadhaar is pending and Bank is expired!
    comp_resp = client.get(f"/api/v1/schemes/{pm_kisan.id}/documents/completion").json()
    assert comp_resp["uploaded_count"] == 2
    assert comp_resp["verified_count"] == 0
    assert comp_resp["completion_percentage"] == 0


def test_aadhaar_ignores_issue_and_expiry_dates_while_other_docs_keep_them(
    client: TestClient,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage_dir(monkeypatch, tmp_path)
    headers = create_logged_in_user(client)

    today = date.today().isoformat()
    future_expiry = (date.today() + timedelta(days=90)).isoformat()

    aadhaar_resp = client.post(
        "/api/v1/documents/upload",
        data={
            "document_type": "aadhaar_card",
            "document_title": "Aadhaar Card",
            "issue_date": today,
            "expiry_date": future_expiry,
        },
        files={"file": ("aadhaar.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=headers,
    )
    assert aadhaar_resp.status_code == 201
    aadhaar_doc = aadhaar_resp.json()
    assert aadhaar_doc["issue_date"] is None
    assert aadhaar_doc["expiry_date"] is None

    update_aadhaar = client.put(
        f"/api/v1/documents/{aadhaar_doc['id']}",
        json={"issue_date": today, "expiry_date": future_expiry},
        headers=headers,
    )
    assert update_aadhaar.status_code == 200
    assert update_aadhaar.json()["issue_date"] is None
    assert update_aadhaar.json()["expiry_date"] is None

    income_resp = client.post(
        "/api/v1/documents/upload",
        data={
            "document_type": "income_certificate",
            "document_title": "Income Certificate",
            "issue_date": today,
            "expiry_date": future_expiry,
        },
        files={"file": ("income.pdf", SYNTHETIC_PDF, "application/pdf")},
        headers=headers,
    )
    assert income_resp.status_code == 201
    assert income_resp.json()["issue_date"] == today
    assert income_resp.json()["expiry_date"] == future_expiry
