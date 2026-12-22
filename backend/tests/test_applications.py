from pathlib import Path

import fitz  # PyMuPDF
from fastapi.testclient import TestClient

from app.models.citizen_profile import CitizenProfile
from app.models.document_extracted_data import DocumentExtractedData
from app.rag.seed_application_forms import seed_verified_application_forms
from app.rag.seed_document_requirements import seed_verified_document_requirements
from app.repositories.scheme_repository import SchemeRepository
from app.services.file_storage_service import LocalPrivateFileStorage
from tests.test_auth import login_sample_user
from tests.test_profiles import auth_headers_for_session, create_logged_in_user
from tests.test_scheme_retrieval import seed_schemes_for_tests


def _patch_storage(monkeypatch, tmp_path: Path) -> Path:
    storage_dir = tmp_path / "private_docs_app"
    storage_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        "app.api.v1.documents.get_file_storage_service",
        lambda: LocalPrivateFileStorage(base_directory=str(storage_dir)),
    )
    monkeypatch.setattr(
        "app.api.v1.ocr.get_file_storage_service",
        lambda: LocalPrivateFileStorage(base_directory=str(storage_dir)),
    )
    return storage_dir


def _build_pdf(lines: list[str]) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 72
    for line in lines:
        page.insert_text((72, y), line, fontsize=11)
        y += 20
    data = doc.tobytes()
    doc.close()
    return data


def test_application_endpoints_require_authentication(client: TestClient) -> None:
    fake_id = "00000000-0000-0000-0000-000000000001"
    assert client.get("/api/v1/applications/forms").status_code == 401
    assert client.get(f"/api/v1/applications/schemes/{fake_id}/form").status_code == 401
    assert client.post(f"/api/v1/applications/schemes/{fake_id}/start").status_code == 401
    assert client.get("/api/v1/applications/").status_code == 401
    assert client.get(f"/api/v1/applications/{fake_id}").status_code == 401
    assert client.post(f"/api/v1/applications/{fake_id}/autofill").status_code == 401
    assert client.put(f"/api/v1/applications/{fake_id}/draft", json={"field_values": {}}).status_code == 401
    assert client.get(f"/api/v1/applications/{fake_id}/preview").status_code == 401
    assert client.post(f"/api/v1/applications/{fake_id}/confirm", json={"acknowledge_responsibility": True}).status_code == 401
    assert client.delete(f"/api/v1/applications/{fake_id}").status_code == 401


def test_scheme_specific_forms_differ_across_schemes(client: TestClient, db_session) -> None:
    seed_schemes_for_tests(db_session)
    forms_created = seed_verified_application_forms(db_session)
    assert forms_created >= 5

    headers = create_logged_in_user(client)
    scheme_repo = SchemeRepository(db_session)
    pm_kisan = scheme_repo.get_by_code("CENTRAL-PM-KISAN")
    nsp = scheme_repo.get_by_code("CENTRAL-NSP-POST-MATRIC")
    assert pm_kisan is not None and nsp is not None

    pm_form = client.get(f"/api/v1/applications/schemes/{pm_kisan.id}/form", headers=headers).json()
    nsp_form = client.get(f"/api/v1/applications/schemes/{nsp.id}/form", headers=headers).json()

    pm_keys = {f["field_key"]: f["field_type"] for f in pm_form["fields"]}
    nsp_keys = {f["field_key"]: f["field_type"] for f in nsp_form["fields"]}

    assert pm_keys["pattadar_passbook_number"] == "text"
    assert pm_keys["land_ownership_type"] == "radio"
    assert pm_keys["dbt_bank_aadhaar_seeded"] == "checkbox"
    assert "institution_name" not in pm_keys

    assert nsp_keys["institution_name"] == "text"
    assert nsp_keys["income_certificate_number"] == "text"
    assert nsp_keys["attendance_confirmation"] == "checkbox"
    assert "cultivable_land_acres" not in nsp_keys


def test_autofill_uses_profile_and_confirmed_ocr_only_without_mutating_sources(
    client: TestClient,
    db_session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage(monkeypatch, tmp_path)
    seed_schemes_for_tests(db_session)
    seed_verified_application_forms(db_session)

    headers = create_logged_in_user(
        client,
        full_name="Ananya Sample",
        email="ananya_app@example.gov",
        mobile="9876500111",
    )

    # Create Module 2 Citizen Profile
    prof_resp = client.post(
        "/api/v1/profiles/",
        json={
            "date_of_birth": "2004-05-12",
            "gender": "female",
            "state": "Telangana",
            "district": "Hyderabad",
            "pincode": "500032",
            "residential_address": "H.No 22, Sample Colony, Hyderabad",
            "highest_qualification": "undergraduate",
            "course_name": "B.Tech CSE",
            "institution_name": "Osmania University",
            "completion_year": 2026,
            "currently_studying": True,
            "occupation_category": "student",
            "income_disclosure_status": "prefer_not_to_disclose",
        },
        headers=headers,
    )
    assert prof_resp.status_code == 201

    # Upload Income Certificate -> backend runs OCR automatically for auto-fill
    income_pdf = _build_pdf(
        [
            "INCOME CERTIFICATE",
            "Citizen Name: Ananya Sample",
            "Certificate Number: INC-2026-777",
            "Annual Income: Rs. 1,45,000/-",
            "Issuing Authority: Tahsildar Serilingampally",
            "Issue Date: 2026-06-10",
        ]
    )
    up_doc = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "income_certificate", "document_title": "Income Cert 2026"},
        files={"file": ("income.pdf", income_pdf, "application/pdf")},
        headers=headers,
    )
    assert up_doc.status_code == 201

    nsp = SchemeRepository(db_session).get_by_code("CENTRAL-NSP-POST-MATRIC")
    assert nsp is not None

    # Start Auto-Fill -> immediately populated from Citizen Profile + backend OCR
    start_resp = client.post(
        f"/api/v1/applications/schemes/{nsp.id}/start",
        json={"reuse_existing_draft": False},
        headers=headers,
    )
    assert start_resp.status_code == 200
    app_data = start_resp.json()
    app_id = app_data["id"]

    # Profile fields populated with provenance='citizen_profile'
    assert app_data["field_values"]["applicant_name"] == "Ananya Sample"
    assert app_data["field_sources"]["applicant_name"]["source"] == "citizen_profile"
    assert app_data["field_values"]["state"] == "Telangana"
    assert app_data["field_values"]["institution_name"] == "Osmania University"

    # Backend OCR fields auto-filled automatically without manual citizen OCR confirmation
    assert app_data["field_values"]["income_certificate_number"] == "INC-2026-777"
    assert app_data["field_sources"]["income_certificate_number"]["source"] == "confirmed_ocr"
    assert app_data["field_values"]["annual_family_income"] == 145000
    assert app_data["field_sources"]["annual_family_income"]["source"] == "confirmed_ocr"

    # Citizen manually edits residential_address first to test preservation on refresh
    draft_resp = client.put(
        f"/api/v1/applications/{app_id}/draft",
        json={"field_values": {"residential_address": "Custom Hostel Block B"}},
        headers=headers,
    )
    assert draft_resp.status_code == 200
    assert (
        draft_resp.json()["field_sources"]["residential_address"]["source"]
        == "edited_from_profile"
    )

    refreshed = client.post(f"/api/v1/applications/{app_id}/autofill", headers=headers).json()
    assert refreshed["field_values"]["income_certificate_number"] == "INC-2026-777"
    assert refreshed["field_values"]["annual_family_income"] == 145000

    # Manual edit in application was preserved during auto-fill refresh
    assert refreshed["field_values"]["residential_address"] == "Custom Hostel Block B"

    # Verify original CitizenProfile and OCR records remained completely unchanged
    db_profile = db_session.query(CitizenProfile).first()
    assert db_profile.residential_address == "H.No 22, Sample Colony, Hyderabad"
    db_ocr = db_session.query(DocumentExtractedData).first()
    assert db_ocr.confirmed_fields["annual_income"] == 145000


def test_incomplete_draft_validation_preview_and_confirm_workflow(
    client: TestClient,
    db_session,
) -> None:
    seed_schemes_for_tests(db_session)
    seed_verified_document_requirements(db_session)
    seed_verified_application_forms(db_session)

    headers = create_logged_in_user(client, full_name="Ravi Farmer", mobile="9876512345")
    pm_kisan = SchemeRepository(db_session).get_by_code("CENTRAL-PM-KISAN")
    assert pm_kisan is not None

    # Start without Module 2 profile -> leaves missing fields blank safely
    started = client.post(f"/api/v1/applications/schemes/{pm_kisan.id}/start", headers=headers).json()
    app_id = started["id"]
    assert started["status"] == "IN_PROGRESS"  # user full_name/mobile/email auto-filled from Module 1
    assert started["completion_percentage"] < 100

    # Save incomplete draft with bad PIN code -> flags validation error without crashing
    bad_draft = client.put(
        f"/api/v1/applications/{app_id}/draft",
        json={"field_values": {"pincode": "123", "cultivable_land_acres": 2.5}},
        headers=headers,
    ).json()
    assert bad_draft["status"] == "IN_PROGRESS"
    assert "pincode" in bad_draft["validation_summary"]["field_errors"]

    # Preview reflects missing required fields & uploaded document checklist references
    preview = client.get(f"/api/v1/applications/{app_id}/preview").json()
    assert preview["is_ready_to_confirm"] is False
    assert len(preview["missing_required_fields"]) > 0
    assert len(preview["document_references"]) >= 3

    # Attempting to confirm incomplete draft fails (422)
    fail_confirm = client.post(
        f"/api/v1/applications/{app_id}/confirm",
        json={"acknowledge_responsibility": True},
        headers=headers,
    )
    assert fail_confirm.status_code == 422

    # Fill all required fields across text, number, date, dropdown, radio, checkbox, address
    complete_resp = client.put(
        f"/api/v1/applications/{app_id}/draft",
        json={
            "field_values": {
                "date_of_birth": "1985-08-15",
                "state": "Telangana",
                "district": "Warangal",
                "pincode": "506002",
                "residential_address": "Village Sample, Mandal Hasanparthy",
                "occupation_category": "farmer",
                "land_ownership_type": "Single Landholder",
                "pattadar_passbook_number": "PAT-998877",
                "cultivable_land_acres": 3.0,
                "dbt_bank_aadhaar_seeded": True,
            }
        },
        headers=headers,
    ).json()
    assert complete_resp["status"] == "READY_FOR_REVIEW"
    assert complete_resp["completion_percentage"] == 100
    assert complete_resp["validation_summary"]["is_valid"] is True

    # Confirm without acknowledgement rejected
    unacked = client.post(
        f"/api/v1/applications/{app_id}/confirm",
        json={"acknowledge_responsibility": False},
        headers=headers,
    )
    assert unacked.status_code == 422

    # Confirm with acknowledgement succeeds -> status='CONFIRMED' (never SUBMITTED)
    confirmed = client.post(
        f"/api/v1/applications/{app_id}/confirm",
        json={"acknowledge_responsibility": True},
        headers=headers,
    ).json()
    assert confirmed["status"] == "CONFIRMED"
    assert confirmed["citizen_acknowledged"] is True
    assert confirmed["confirmed_at"] is not None

    history = client.get("/api/v1/applications/").json()
    assert history["total"] == 1
    assert history["items"][0]["status"] == "CONFIRMED"


def test_cross_user_application_isolation_and_delete(
    client: TestClient,
    db_session,
) -> None:
    seed_schemes_for_tests(db_session)
    seed_verified_application_forms(db_session)
    pm_kisan = SchemeRepository(db_session).get_by_code("CENTRAL-PM-KISAN")
    assert pm_kisan is not None

    headers_a = create_logged_in_user(client, email="app_a@example.gov", mobile="9876533001")
    app_id = client.post(f"/api/v1/applications/schemes/{pm_kisan.id}/start", headers=headers_a).json()["id"]

    headers_b = create_logged_in_user(client, email="app_b@example.gov", mobile="9876533002")
    assert client.get(f"/api/v1/applications/{app_id}", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/applications/{app_id}/autofill", headers=headers_b).status_code == 404
    assert (
        client.put(
            f"/api/v1/applications/{app_id}/draft",
            json={"field_values": {"pincode": "500001"}},
            headers=headers_b,
        ).status_code
        == 404
    )
    assert client.get(f"/api/v1/applications/{app_id}/preview", headers=headers_b).status_code == 404
    assert (
        client.post(
            f"/api/v1/applications/{app_id}/confirm",
            json={"acknowledge_responsibility": True},
            headers=headers_b,
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/applications/{app_id}", headers=headers_b).status_code == 404

    # Re-authenticate Owner A and verify clean deletion
    login_a = login_sample_user(client, email="app_a@example.gov")
    assert login_a.status_code == 200
    headers_a_fresh = auth_headers_for_session(client)
    del_resp = client.delete(f"/api/v1/applications/{app_id}", headers=headers_a_fresh)
    assert del_resp.status_code == 200
    assert client.get("/api/v1/applications/", headers=headers_a_fresh).json()["total"] == 0
