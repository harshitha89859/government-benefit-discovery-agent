import io
from pathlib import Path

import fitz  # PyMuPDF
from fastapi.testclient import TestClient
from PIL import Image

from app.models.citizen_profile import CitizenProfile
from app.services.file_storage_service import LocalPrivateFileStorage
from app.services.ocr_extraction_service import OcrExtractionService
from tests.test_profiles import create_logged_in_user


def _patch_storage_dirs(monkeypatch, tmp_path: Path) -> Path:
    storage_dir = tmp_path / "private_docs_ocr"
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


def _build_synthetic_pdf(lines: list[str]) -> bytes:
    """Create an in-memory searchable PDF using PyMuPDF containing synthetic test text."""
    doc = fitz.open()
    page = doc.new_page()
    y = 72
    for line in lines:
        page.insert_text((72, y), line, fontsize=11)
        y += 20
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _build_synthetic_png() -> bytes:
    """Create an in-memory RGB PNG image with Pillow for OpenCV/Tesseract pipeline tests."""
    img = Image.new("RGB", (500, 300), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_ocr_endpoints_require_authentication(client: TestClient) -> None:
    fake_id = "00000000-0000-0000-0000-000000000001"
    assert client.post(f"/api/v1/ocr/documents/{fake_id}/process").status_code == 401
    assert client.get("/api/v1/ocr/jobs").status_code == 401
    assert client.get(f"/api/v1/ocr/documents/{fake_id}/history").status_code == 401
    assert client.get(f"/api/v1/ocr/jobs/{fake_id}").status_code == 401
    assert client.put(f"/api/v1/ocr/jobs/{fake_id}/review", json={"fields": {}}).status_code == 401
    assert client.post(f"/api/v1/ocr/jobs/{fake_id}/confirm", json={"acknowledge_accuracy": True}).status_code == 401
    assert client.get("/api/v1/ocr/confirmed-data").status_code == 401


def test_ocr_digital_pdf_income_certificate_extraction_review_and_confirm(
    client: TestClient,
    db_session,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage_dirs(monkeypatch, tmp_path)
    headers = create_logged_in_user(client)

    pdf_bytes = _build_synthetic_pdf(
        [
            "GOVERNMENT SAMPLE INCOME CERTIFICATE",
            "Citizen Name: Sample Citizen",
            "Certificate Number: TEST-001",
            "Annual Income: Rs. 1,20,000/-",
            "Issuing Authority: Sample Revenue Tahsildar",
            "Issue Date: 2026-06-10",
        ]
    )

    upload_resp = client.post(
        "/api/v1/documents/upload",
        data={
            "document_type": "income_certificate",
            "document_title": "Synthetic Income Certificate 2026",
        },
        files={"file": ("income_cert.pdf", pdf_bytes, "application/pdf")},
        headers=headers,
    )
    assert upload_resp.status_code == 201
    doc_id = upload_resp.json()["id"]

    # Step 1 & 2 & 3 & 4 & 5 & 6: Run OCR on the Module 5 private document
    ocr_resp = client.post(f"/api/v1/ocr/documents/{doc_id}/process", headers=headers)
    assert ocr_resp.status_code == 200
    body = ocr_resp.json()
    job_id = body["id"]

    assert body["ocr_engine"] == "pymupdf_text"
    assert body["extraction_method"] == "pymupdf_text"
    assert body["processing_status"] == "needs_review"
    assert body["confidence_score"] == 100.0
    assert "not verify document authenticity" in body["authenticity_disclaimer"].lower()

    extracted = body["extracted_data"]
    assert extracted["raw_extracted_fields"]["citizen_name"] == "Sample Citizen"
    assert extracted["raw_extracted_fields"]["certificate_number"] == "TEST-001"
    assert extracted["raw_extracted_fields"]["annual_income"] == 120000
    assert extracted["raw_extracted_fields"]["issuing_authority"] == "Sample Revenue Tahsildar"
    assert extracted["raw_extracted_fields"]["issue_date"] == "2026-06-10"
    assert extracted["raw_extracted_fields"]["expiry_date"] is None
    assert extracted["is_confirmed"] is False

    # Verify Module 5 verification status was NOT altered by OCR
    doc_check = client.get(f"/api/v1/documents/{doc_id}").json()
    assert doc_check["status"] == "pending_verification"

    # Step 8: Citizen edits annual_income and adds expiry_date manually, saves draft
    draft_resp = client.put(
        f"/api/v1/ocr/jobs/{job_id}/review",
        json={
            "fields": {
                "annual_income": 135000,
                "expiry_date": "2027-03-31",
            }
        },
        headers=headers,
    )
    assert draft_resp.status_code == 200
    draft_data = draft_resp.json()["extracted_data"]
    # Original raw OCR value preserved separately from citizen edit!
    assert draft_data["raw_extracted_fields"]["annual_income"] == 120000
    assert draft_data["citizen_edited_fields"]["annual_income"] == 135000
    assert draft_data["effective_fields"]["annual_income"] == 135000
    assert draft_data["field_metadata"]["annual_income"]["source"] == "citizen_edited"
    assert draft_data["field_metadata"]["expiry_date"]["source"] == "manual"
    assert draft_data["review_status"] == "draft_saved"
    assert draft_data["is_confirmed"] is False

    # Step 9: Explicit confirmation without checkbox fails; with checkbox succeeds
    unacked = client.post(
        f"/api/v1/ocr/jobs/{job_id}/confirm",
        json={"acknowledge_accuracy": False},
        headers=headers,
    )
    assert unacked.status_code == 422

    confirm_resp = client.post(
        f"/api/v1/ocr/jobs/{job_id}/confirm",
        json={"acknowledge_accuracy": True},
        headers=headers,
    )
    assert confirm_resp.status_code == 200
    confirmed_body = confirm_resp.json()
    assert confirmed_body["processing_status"] == "confirmed"
    assert confirmed_body["extracted_data"]["is_confirmed"] is True
    assert confirmed_body["extracted_data"]["confirmed_fields"]["annual_income"] == 135000

    # Module 7 Auto-Fill endpoint exposes confirmed records
    autofill_resp = client.get("/api/v1/ocr/confirmed-data")
    assert autofill_resp.status_code == 200
    autofill_body = autofill_resp.json()
    assert autofill_body["profile_overwrite_policy"] == "manual_review_required_never_auto_overwrite"
    assert len(autofill_body["records"]) == 1
    assert autofill_body["merged_autofill_fields"]["certificate_number"] == "TEST-001"
    assert autofill_body["merged_autofill_fields"]["annual_income"] == 135000

    # Confirming OCR never auto-creates or overwrites CitizenProfile
    assert db_session.query(CitizenProfile).count() == 0

    # OCR history preserved for document and user
    doc_hist = client.get(f"/api/v1/ocr/documents/{doc_id}/history").json()
    assert doc_hist["total"] == 1
    all_jobs = client.get("/api/v1/ocr/jobs").json()
    assert all_jobs["total"] == 1


def test_ocr_image_preprocessing_and_tesseract_engine(
    client: TestClient,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage_dirs(monkeypatch, tmp_path)
    headers = create_logged_in_user(client, email="res@example.gov", mobile="9876543211")

    monkeypatch.setattr(
        "app.services.ocr_engine_service.resolve_tesseract_command",
        lambda _cmd="": "tesseract",
    )
    import pytesseract

    monkeypatch.setattr(
        pytesseract,
        "image_to_data",
        lambda _img, output_type=None: {
            "conf": ["92", "88", "90"],
            "text": ["Residence", "Certificate", "Telangana"],
        },
    )
    monkeypatch.setattr(
        pytesseract,
        "image_to_string",
        lambda _img: (
            "RESIDENCE CERTIFICATE\n"
            "Citizen Name: Asha Verma\n"
            "Address: H.No 14-2, Sample Nagar\n"
            "District: Hyderabad\n"
            "State: Telangana\n"
            "Certificate Number: RES-2026-99\n"
            "Date of Issue: 15/05/2026\n"
        ),
    )

    up_resp = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "residence_certificate", "document_title": "Residence Proof"},
        files={"file": ("residence.png", _build_synthetic_png(), "image/png")},
        headers=headers,
    )
    assert up_resp.status_code == 201
    doc_id = up_resp.json()["id"]

    ocr_resp = client.post(f"/api/v1/ocr/documents/{doc_id}/process", headers=headers)
    assert ocr_resp.status_code == 200
    body = ocr_resp.json()
    assert body["ocr_engine"] == "tesseract"
    assert body["extraction_method"] == "image_ocr"
    assert "opencv_grayscale" in body["preprocessing_steps"]
    assert body["confidence_score"] == 90.0

    fields = body["extracted_data"]["raw_extracted_fields"]
    assert fields["citizen_name"] == "Asha Verma"
    assert fields["district"] == "Hyderabad"
    assert fields["state"] == "Telangana"
    assert fields["certificate_number"] == "RES-2026-99"
    assert fields["issue_date"] == "2026-05-15"


def test_ocr_validation_flags_missing_unreadable_and_invalid_without_guessing(
    client: TestClient,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage_dirs(monkeypatch, tmp_path)
    headers = create_logged_in_user(client, email="edu@example.gov", mobile="9876543212")

    # Educational PDF missing completion_year and having unreadable course
    edu_pdf = _build_synthetic_pdf(
        [
            "PROVISIONAL EDUCATIONAL CERTIFICATE",
            "Student Name: Rohan Sample",
            "Institution Name: Sample State University",
            "Qualification: Undergraduate",
            "Course: ???",
        ]
    )
    up_edu = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "educational_certificate", "document_title": "Degree Certificate"},
        files={"file": ("degree.pdf", edu_pdf, "application/pdf")},
        headers=headers,
    )
    doc_id = up_edu.json()["id"]

    res = client.post(f"/api/v1/ocr/documents/{doc_id}/process", headers=headers).json()
    job_id = res["id"]
    val_summary = res["extracted_data"]["validation_summary"]
    assert val_summary["is_valid"] is False
    assert "completion_year" in val_summary["missing_fields"]
    assert "course" in val_summary["unreadable_fields"]
    assert res["extracted_data"]["raw_extracted_fields"]["course"] is None

    # Attempting to save invalid year during review is rejected cleanly
    bad_edit = client.put(
        f"/api/v1/ocr/jobs/{job_id}/review",
        json={"fields": {"completion_year": 1800}},
        headers=headers,
    )
    assert bad_edit.status_code == 422

    # Caste certificate with malformed issue date -> flagged invalid without silent guessing
    caste_pdf = _build_synthetic_pdf(
        [
            "COMMUNITY / CASTE CERTIFICATE",
            "Citizen Name: Sample Applicant",
            "Certificate Number: CAST-101",
            "Issuing Authority: Sample MRO",
            "Issue Date: 31/15/2025",
            "Category: BC-D",
        ]
    )
    up_caste = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "caste_certificate", "document_title": "Caste Cert"},
        files={"file": ("caste.pdf", caste_pdf, "application/pdf")},
        headers=headers,
    )
    caste_res = client.post(
        f"/api/v1/ocr/documents/{up_caste.json()['id']}/process",
        headers=headers,
    ).json()
    assert caste_res["extracted_data"]["raw_extracted_fields"]["category"] == "BC-D"
    assert caste_res["extracted_data"]["raw_extracted_fields"]["issue_date"] is None
    assert "issue_date" in caste_res["extracted_data"]["validation_summary"]["invalid_fields"]


def test_ocr_cross_user_isolation_and_missing_tesseract_graceful_failure(
    client: TestClient,
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_storage_dirs(monkeypatch, tmp_path)
    headers_a = create_logged_in_user(client, email="owner_ocr@example.gov", mobile="9876543220")

    pdf_bytes = _build_synthetic_pdf(
        [
            "Citizen Name: Owner User",
            "Certificate Number: OWN-1",
            "Annual Income: 90000",
            "Issuing Authority: Revenue",
            "Issue Date: 2026-01-10",
        ]
    )
    doc_id = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "income_certificate", "document_title": "Owner Income"},
        files={"file": ("owner.pdf", pdf_bytes, "application/pdf")},
        headers=headers_a,
    ).json()["id"]
    job_id = client.post(f"/api/v1/ocr/documents/{doc_id}/process", headers=headers_a).json()["id"]

    # Simulate missing tesseract binary for PNG upload by Owner
    monkeypatch.setattr(
        "app.services.ocr_engine_service.resolve_tesseract_command",
        lambda _cmd="": None,
    )
    png_doc_id = client.post(
        "/api/v1/documents/upload",
        data={"document_type": "income_certificate", "document_title": "Scanned PNG"},
        files={"file": ("scan.png", _build_synthetic_png(), "image/png")},
        headers=headers_a,
    ).json()["id"]
    failed_ocr = client.post(
        f"/api/v1/ocr/documents/{png_doc_id}/process",
        headers=headers_a,
    )
    assert failed_ocr.status_code == 200
    assert failed_ocr.json()["processing_status"] == "failed"
    assert "tesseract" in failed_ocr.json()["error_message"].lower()

    # Cross-user Citizen B cannot process, read, edit, or confirm Citizen A's document/job
    headers_b = create_logged_in_user(client, email="other_ocr@example.gov", mobile="9876543221")
    assert client.post(f"/api/v1/ocr/documents/{doc_id}/process", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/ocr/documents/{doc_id}/history", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/ocr/jobs/{job_id}", headers=headers_b).status_code == 404
    assert (
        client.put(
            f"/api/v1/ocr/jobs/{job_id}/review",
            json={"fields": {"annual_income": 50000}},
            headers=headers_b,
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/ocr/jobs/{job_id}/confirm",
            json={"acknowledge_accuracy": True},
            headers=headers_b,
        ).status_code
        == 404
    )


def test_ocr_optional_llm_grounding_prevents_hallucination() -> None:
    class FakeLLM:
        def is_configured(self) -> bool:
            return True

        def invoke_with_retry(self, _messages) -> str:
            # Grounded issuing_authority IS in text; hallucinated expiry_date is NOT in text
            return '{"issuing_authority": "Telangana Revenue Office", "expiry_date": "2099-12-31"}'

    extractor = OcrExtractionService(llm_service=FakeLLM())
    result = extractor.extract_and_validate(
        document_type="income_certificate",
        ocr_text="Citizen Name: Kiran\nIssued under seal of Telangana Revenue Office\n",
        ocr_confidence=95.0,
        use_llm_override=True,
    )
    assert result.raw_extracted_fields["issuing_authority"] == "Telangana Revenue Office"
    assert result.raw_extracted_fields["expiry_date"] is None


def test_ocr_aadhaar_field_specs_exclude_issue_and_expiry_dates() -> None:
    from app.schemas.ocr import get_field_specs_for_document_type

    aadhaar_keys = {spec["key"] for spec in get_field_specs_for_document_type("aadhaar_card")}
    assert "issue_date" not in aadhaar_keys
    assert "expiry_date" not in aadhaar_keys
    assert {"citizen_name", "certificate_number", "issuing_authority", "address"}.issubset(aadhaar_keys)

    default_keys = {spec["key"] for spec in get_field_specs_for_document_type("other")}
    assert {"issue_date", "expiry_date"}.issubset(default_keys)


def test_ocr_real_indian_document_formats_without_strict_colons() -> None:
    extractor = OcrExtractionService()
    aadhaar_result = extractor.extract_and_validate(
        document_type="aadhaar_card",
        ocr_text=(
            "Government of India\n"
            "Ananya Sample\n"
            "DOB: 12/05/2004\n"
            "Female\n"
            "1234 5678 9012\n"
            "Address:\n"
            "H.No 22 Sample Colony\n"
            "Hyderabad district Telangana 500032\n"
        ),
        ocr_confidence=92.0,
        use_llm_override=False,
    )
    fields = aadhaar_result.raw_extracted_fields
    assert fields["citizen_name"] == "Ananya Sample"
    assert fields["certificate_number"] == "1234 5678 9012"
    assert fields["date_of_birth"] == "2004-05-12"
    assert fields["gender"] == "female"
    assert fields["district"] == "Hyderabad"
    assert fields["state"] == "Telangana"
    assert fields["pincode"] == "500032"
    assert "H.No 22 Sample Colony" in fields["address"]


def test_ocr_meeseva_income_and_bonafide_prevent_currency_pincode_and_officer_name() -> None:
    extractor = OcrExtractionService()
    inc = extractor.extract_and_validate(
        document_type="income_certificate",
        ocr_text=(
            "GOVERNMENT OF TELANGANA\n"
            "REVENUE DEPARTMENT\n"
            "Application No\n"
            "IC022332931169\n"
            "Date : 27/04/2023\n"
            "This is to certify that the annual income from all Sources of Sri/Srimathi/Kumari THOTA RAMESH\n"
            "D/o: THOTA ANKITHA Village / Town Kondapalkala Door No 11-43\n"
            "Mandal Manakondur District KARIMNAGAR Rs, 149000,00 (Rupees One Lakh Forty Thousand only)\n"
            "Digitally Signed Name : AZMATH NAWAZ MOHAMMED =\n"
        ),
        ocr_confidence=78.0,
        use_llm_override=False,
    )
    inc_f = inc.raw_extracted_fields
    assert inc_f["certificate_number"] == "IC022332931169"
    assert inc_f["annual_income"] == 140000
    assert inc_f["issue_date"] == "2023-04-27"
    assert inc_f["district"] == "KARIMNAGAR"
    assert inc_f["mandal"] == "Manakondur"
    assert inc_f["state"] == "Telangana"
    assert inc_f["pincode"] is None
    assert inc_f["citizen_name"] != "AZMATH NAWAZ MOHAMMED ="

    bonafide = extractor.extract_and_validate(
        document_type="educational_certificate",
        ocr_text=(
            "KAMALA INSTITUTE OF TECHNOLOGY & SCIENCE\n"
            "SINGAPUR, HUZURABAD - 505-468; Dist. : KARIMNAGAR, (T.S.) INDIA.\n"
            "BONAFIDE CERTIFICATE\n"
            "This is to Certify that Ms. THOTA ANKITHA is a Bonafide Student of\n"
            "B.Tech Computer Science Engineering\n"
            "during the Academic year 2020-2024.\n"
        ),
        ocr_confidence=80.0,
        use_llm_override=False,
    )
    edu_f = bonafide.raw_extracted_fields
    assert edu_f["institution_name"] == "KAMALA INSTITUTE OF TECHNOLOGY & SCIENCE"
    assert edu_f["qualification"] == "undergraduate"
    assert edu_f["course"] == "Computer Science and Engineering"
    assert edu_f["completion_year"] == 2024
    assert edu_f["pincode"] == "505468"
    assert edu_f["district"] == "KARIMNAGAR"
    assert edu_f["state"] == "Telangana"
    assert edu_f["certificate_number"] is None
