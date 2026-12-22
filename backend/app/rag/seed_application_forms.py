"""Seed scheme-specific application form templates with profile and confirmed-OCR field mappings."""

from typing import Any

from sqlalchemy.orm import Session

from app.models.scheme import Scheme
from app.models.scheme_application_form import SchemeApplicationForm
from app.models.scheme_application_form_field import SchemeApplicationFormField
from app.repositories.application_repository import ApplicationRepository
from app.repositories.scheme_repository import SchemeRepository

SECTION_META: dict[str, dict[str, Any]] = {
    "personal": {
        "key": "personal",
        "title": "Personal Information",
        "description": "Basic applicant identity details verified against your Citizen Profile.",
        "order": 1,
    },
    "address": {
        "key": "address",
        "title": "Address Information",
        "description": "State, district, PIN code, and residential contact details.",
        "order": 2,
    },
    "education": {
        "key": "education",
        "title": "Education Details",
        "description": "Current enrollment, qualification, and institution details.",
        "order": 3,
    },
    "occupation": {
        "key": "occupation",
        "title": "Occupation Details",
        "description": "Employment, farming, artisan trade, or enterprise details.",
        "order": 4,
    },
    "income": {
        "key": "income",
        "title": "Income Details",
        "description": "Household and personal income details with certificate references.",
        "order": 5,
    },
    "family": {
        "key": "family",
        "title": "Family Information",
        "description": "Household composition relevant to scheme guidelines.",
        "order": 6,
    },
    "scheme_specific": {
        "key": "scheme_specific",
        "title": "Additional Scheme-Specific Information",
        "description": "Declarations and scheme-specific identifiers required before review.",
        "order": 7,
    },
}


def _f(
    section_key: str,
    field_key: str,
    label: str,
    field_type: str = "text",
    *,
    required: bool = True,
    description: str | None = None,
    instructions: str | None = None,
    options: list[str] | None = None,
    profile_key: str | None = None,
    ocr_key: str | None = None,
    ocr_doc_type: str | None = None,
    validation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "section_key": section_key,
        "field_key": field_key,
        "field_label": label,
        "field_type": field_type,
        "is_required": required,
        "description": description,
        "instructions": instructions,
        "options": options,
        "profile_mapping_key": profile_key,
        "ocr_mapping_key": ocr_key,
        "ocr_document_type": ocr_doc_type,
        "validation_rules": validation,
    }


def _core_personal_fields() -> list[dict[str, Any]]:
    return [
        _f(
            "personal",
            "applicant_name",
            "Applicant Full Name",
            "text",
            description="Full legal name of the citizen applying for the benefit.",
            instructions="Matches your registered Citizen Account or confirmed official certificate.",
            profile_key="personal.full_name",
            ocr_key="citizen_name",
        ),
        _f(
            "personal",
            "date_of_birth",
            "Date of Birth",
            "date",
            description="Applicant date of birth in YYYY-MM-DD format.",
            instructions="Use YYYY-MM-DD format.",
            profile_key="personal.date_of_birth",
            ocr_key="date_of_birth",
        ),
        _f(
            "personal",
            "gender",
            "Gender",
            "dropdown",
            required=False,
            options=["female", "male", "other", "prefer_not_to_say"],
            profile_key="personal.gender",
            ocr_key="gender",
        ),
        _f(
            "personal",
            "mobile_number",
            "Mobile Number",
            "text",
            description="10-digit Indian mobile number for status updates.",
            profile_key="personal.mobile_number",
            validation={"pattern": r"^[6-9]\d{9}$", "pattern_message": "Enter a valid 10-digit Indian mobile number."},
        ),
        _f(
            "personal",
            "email_address",
            "Email Address",
            "text",
            required=False,
            profile_key="personal.email",
        ),
    ]


def _core_address_fields(*, include_cert_no: bool = False) -> list[dict[str, Any]]:
    fields = [
        _f("address", "state", "State", "text", profile_key="location.state", ocr_key="state", ocr_doc_type="residence_certificate"),
        _f("address", "district", "District", "text", profile_key="location.district", ocr_key="district", ocr_doc_type="residence_certificate"),
        _f("address", "mandal_or_taluk", "Mandal / Taluk", "text", required=False, profile_key="location.mandal"),
        _f(
            "address",
            "pincode",
            "PIN Code",
            "text",
            profile_key="location.pincode",
            ocr_key="pincode",
            validation={"pattern": r"^\d{6}$", "pattern_message": "PIN Code must be 6 digits."},
        ),
        _f(
            "address",
            "residential_address",
            "Residential Address",
            "address",
            required=False,
            description="Complete house/street/village/city address.",
            profile_key="location.residential_address",
            ocr_key="address",
            ocr_doc_type="residence_certificate",
        ),
    ]
    if include_cert_no:
        fields.append(
            _f(
                "address",
                "residence_certificate_number",
                "Residence / Domicile Certificate Number",
                "text",
                required=True,
                instructions="Auto-filled from confirmed Residence Certificate OCR if available.",
                ocr_key="certificate_number",
                ocr_doc_type="residence_certificate",
            )
        )
    return fields


def _scholarship_fields(is_telangana: bool = False) -> list[dict[str, Any]]:
    return [
        _f(
            "personal",
            "applicant_name",
            "Student Full Name",
            "text",
            profile_key="personal.full_name",
            ocr_key="student_name",
            ocr_doc_type="educational_certificate",
        ),
        _f("personal", "date_of_birth", "Date of Birth", "date", profile_key="personal.date_of_birth", ocr_key="date_of_birth"),
        _f("personal", "mobile_number", "Mobile Number", "text", profile_key="personal.mobile_number", validation={"pattern": r"^[6-9]\d{9}$", "pattern_message": "Enter a valid 10-digit Indian mobile number."}),
        *_core_address_fields(include_cert_no=is_telangana),
        _f(
            "education",
            "highest_qualification",
            "Current / Qualifying Level",
            "dropdown",
            options=["intermediate_higher_secondary", "diploma", "undergraduate", "postgraduate", "doctoral_degree", "other"],
            profile_key="education.highest_qualification",
            ocr_key="qualification",
            ocr_doc_type="educational_certificate",
        ),
        _f(
            "education",
            "institution_name",
            "Institution / College Name",
            "text",
            profile_key="education.institution_name",
            ocr_key="institution_name",
            ocr_doc_type="educational_certificate",
        ),
        _f(
            "education",
            "course_name",
            "Course / Program Name",
            "text",
            profile_key="education.course_name",
            ocr_key="course",
            ocr_doc_type="educational_certificate",
        ),
        _f(
            "education",
            "completion_year",
            "Current / Expected Passing Year",
            "number",
            required=False,
            profile_key="education.completion_year",
            ocr_key="completion_year",
            ocr_doc_type="educational_certificate",
            validation={"min": 1980, "max": 2035},
        ),
        _f(
            "income",
            "annual_family_income",
            "Annual Family Income (INR)",
            "number",
            description="Official annual household income from your Citizen Profile or Income Certificate.",
            profile_key="income.annual_family_income",
            ocr_key="annual_income",
            ocr_doc_type="income_certificate",
            validation={"min": 0},
        ),
        _f(
            "income",
            "income_certificate_number",
            "Income Certificate Number",
            "text",
            instructions="Auto-filled from confirmed Income Certificate OCR.",
            ocr_key="certificate_number",
            ocr_doc_type="income_certificate",
        ),
        _f(
            "scheme_specific",
            "social_category",
            "Social / Caste Category",
            "dropdown",
            required=is_telangana,
            options=["SC", "ST", "BC", "EBC", "Minority", "General", "Other"],
            ocr_key="category",
            ocr_doc_type="caste_certificate",
        ),
        _f(
            "scheme_specific",
            "caste_certificate_number",
            "Caste Certificate Number",
            "text",
            required=False,
            ocr_key="certificate_number",
            ocr_doc_type="caste_certificate",
        ),
        _f(
            "scheme_specific",
            "attendance_confirmation",
            "I confirm regular enrollment and required attendance at the recognized institution.",
            "checkbox",
            required=True,
        ),
    ]


def _farmer_fields(is_telangana: bool = False) -> list[dict[str, Any]]:
    return [
        *_core_personal_fields(),
        *_core_address_fields(),
        _f(
            "occupation",
            "occupation_category",
            "Primary Occupation",
            "dropdown",
            options=["farmer", "self_employed", "daily_wage_worker", "other"],
            profile_key="occupation.occupation_category",
        ),
        _f(
            "income",
            "annual_family_income",
            "Annual Family Income (INR)",
            "number",
            required=False,
            profile_key="income.annual_family_income",
            ocr_key="annual_income",
            ocr_doc_type="income_certificate",
            validation={"min": 0},
        ),
        _f(
            "family",
            "family_members_count",
            "Number of Family Members",
            "number",
            required=False,
            profile_key="family.total_members",
            validation={"min": 0, "max": 30},
        ),
        _f(
            "scheme_specific",
            "land_ownership_type",
            "Cultivable Landholding Type",
            "radio",
            options=["Single Landholder", "Joint Landholder"],
        ),
        _f(
            "scheme_specific",
            "pattadar_passbook_number",
            "Land Record / Pattadar Passbook Number",
            "text",
            instructions="Auto-filled from confirmed Land Ownership document OCR if uploaded.",
            ocr_key="certificate_number",
            ocr_doc_type="land_ownership_document",
        ),
        _f(
            "scheme_specific",
            "cultivable_land_acres",
            "Cultivable Land Area (Acres)",
            "number",
            required=True,
            validation={"min": 0.01, "max": 500},
        ),
        _f(
            "scheme_specific",
            "dbt_bank_aadhaar_seeded",
            "My bank account is active and seeded for Aadhaar Direct Benefit Transfer (DBT).",
            "checkbox",
            required=True,
        ),
    ] + (
        [
            _f(
                "scheme_specific",
                "dharani_survey_reference",
                "Dharani / Village Survey Number",
                "text",
                required=False,
            )
        ]
        if is_telangana
        else []
    )


SCHEME_FORM_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "CENTRAL-PM-KISAN": {
        "form_name": "PM-KISAN Farmer Registration Preparation Form",
        "form_description": "Prepare personal, address, landholding, and DBT bank readiness details for PM-KISAN.",
        "fields": _farmer_fields(is_telangana=False),
    },
    "TG-RYTHU-INVESTMENT": {
        "form_name": "Telangana Farmer Investment Support Preparation Form",
        "form_description": "Prepare Telangana agricultural landholder, Pattadar passbook, and Mandal details.",
        "fields": _farmer_fields(is_telangana=True),
    },
    "CENTRAL-NSP-POST-MATRIC": {
        "form_name": "National Scholarship Portal (NSP) Preparation Form",
        "form_description": "Prepare student identity, academic enrollment, and income certificate details for NSP.",
        "fields": _scholarship_fields(is_telangana=False),
    },
    "TG-EPASS-SCHOLARSHIP": {
        "form_name": "Telangana ePASS Post-Matric Scholarship Form",
        "form_description": "Prepare Telangana domicile, academic bonafide, MeeSeva income, and caste details for ePASS.",
        "fields": _scholarship_fields(is_telangana=True),
    },
    "CENTRAL-AB-PMJAY": {
        "form_name": "AB-PMJAY Household Health Coverage Form",
        "form_description": "Prepare family identification and beneficiary verification details for AB-PMJAY.",
        "fields": [
            *_core_personal_fields(),
            *_core_address_fields(),
            _f("family", "family_members_count", "Total Family Members", "number", profile_key="family.total_members", validation={"min": 1, "max": 30}),
            _f("scheme_specific", "ration_card_number", "Ration Card / Family ID Number", "text", required=False, ocr_key="certificate_number", ocr_doc_type="ration_card"),
            _f("scheme_specific", "senior_citizen_coverage", "Applying under Senior Citizen (70+ years) category?", "radio", options=["Yes", "No"]),
            _f("scheme_specific", "ekyc_consent", "I agree to complete Aadhaar e-KYC on the official NHA portal.", "checkbox", required=True),
        ],
    },
    "CENTRAL-PMAY-URBAN": {
        "form_name": "PMAY-Urban Beneficiary Application Form",
        "form_description": "Prepare household income, urban residence, and housing vertical preferences for PMAY-U.",
        "fields": [
            *_core_personal_fields(),
            *_core_address_fields(include_cert_no=True),
            _f("income", "annual_family_income", "Annual Household Income (INR)", "number", profile_key="income.annual_family_income", ocr_key="annual_income", ocr_doc_type="income_certificate", validation={"min": 0}),
            _f("income", "income_certificate_number", "Income Certificate Number", "text", ocr_key="certificate_number", ocr_doc_type="income_certificate"),
            _f("family", "family_members_count", "Household Members Count", "number", required=False, profile_key="family.total_members", validation={"min": 1, "max": 30}),
            _f("scheme_specific", "owns_pucca_house", "Does any family member own a pucca house in India?", "radio", options=["No", "Yes"]),
            _f("scheme_specific", "housing_vertical", "Preferred PMAY-U Component", "dropdown", options=["Beneficiary-Led Construction (BLC)", "Affordable Housing in Partnership (AHP)", "Interest Subsidy Scheme (ISS)"]),
        ],
    },
    "CENTRAL-PMMY-MUDRA": {
        "form_name": "Pradhan Mantri Mudra Yojana (PMMY) Loan Prep Form",
        "form_description": "Prepare applicant profile, enterprise details, and Mudra credit tier for bank/JanSamarth application.",
        "fields": [
            *_core_personal_fields(),
            *_core_address_fields(),
            _f("occupation", "occupation_category", "Applicant Activity Category", "dropdown", options=["business_owner", "self_employed", "other"], profile_key="occupation.occupation_category"),
            _f("occupation", "enterprise_name", "Enterprise / Business Name", "text", profile_key="occupation.organization_name"),
            _f("income", "annual_personal_income", "Estimated Annual Business Income (INR)", "number", required=False, profile_key="income.annual_personal_income", validation={"min": 0}),
            _f("scheme_specific", "mudra_loan_tier", "Mudra Loan Category", "dropdown", options=["Shishu (Up to Rs. 50,000)", "Kishore (Rs. 50,001 to Rs. 5 Lakh)", "Tarun (Rs. 5 Lakh to Rs. 10 Lakh)"]),
            _f("scheme_specific", "requested_loan_amount", "Requested Credit Amount (INR)", "number", validation={"min": 1000, "max": 2000000}),
            _f("scheme_specific", "non_farm_declaration", "Enterprise operates in eligible manufacturing, trading, services, or allied sector.", "checkbox", required=True),
        ],
    },
    "CENTRAL-PM-VISHWAKARMA": {
        "form_name": "PM Vishwakarma Artisan Registration Form",
        "form_description": "Prepare traditional artisan trade, CSC readiness, and credit preference details.",
        "fields": [
            *_core_personal_fields(),
            *_core_address_fields(),
            _f("occupation", "occupation_category", "Employment Type", "dropdown", options=["self_employed", "daily_wage_worker", "business_owner", "other"], profile_key="occupation.occupation_category"),
            _f("scheme_specific", "artisan_trade", "Traditional Craft / Trade", "dropdown", options=["Carpenter", "Blacksmith", "Potter", "Mason", "Tailor", "Goldsmith", "Cobbler", "Barber", "Weaver", "Other Notified Trade"]),
            _f("scheme_specific", "requires_toolkit_credit", "Interested in Rs. 15,000 Toolkit Voucher & Skill Training?", "radio", options=["Yes", "No"]),
            _f("scheme_specific", "self_employment_declaration", "I work on a self-employed basis with hands and tools in the selected trade.", "checkbox", required=True),
        ],
    },
    "CENTRAL-SUKANYA-SAMRIDDHI": {
        "form_name": "Sukanya Samriddhi Yojana (SSY) Account Prep Form",
        "form_description": "Prepare parent/guardian KYC and girl child eligibility details for Post Office / Bank branch visit.",
        "fields": [
            *_core_personal_fields(),
            *_core_address_fields(),
            _f("family", "family_members_count", "Family Members Count", "number", required=False, profile_key="family.total_members", validation={"min": 1, "max": 20}),
            _f("scheme_specific", "girl_child_name", "Girl Child Full Name", "text"),
            _f("scheme_specific", "girl_child_dob", "Girl Child Date of Birth", "date", instructions="Must be below 10 years of age at account opening."),
            _f("scheme_specific", "birth_certificate_number", "Girl Child Birth Certificate Number", "text", ocr_key="certificate_number", ocr_doc_type="birth_certificate"),
            _f("scheme_specific", "initial_deposit_inr", "Planned Initial Deposit (INR)", "number", validation={"min": 250, "max": 150000}),
        ],
    },
    "CENTRAL-ATAL-PENSION": {
        "form_name": "Atal Pension Yojana (APY) Enrollment Prep Form",
        "form_description": "Prepare age, non-taxpayer declaration, and desired monthly pension slab.",
        "fields": [
            *_core_personal_fields(),
            *_core_address_fields(),
            _f("occupation", "occupation_category", "Occupation Sector", "dropdown", options=["daily_wage_worker", "self_employed", "farmer", "homemaker", "other"], profile_key="occupation.occupation_category"),
            _f("income", "annual_personal_income", "Annual Personal Income (INR)", "number", required=False, profile_key="income.annual_personal_income", validation={"min": 0}),
            _f("scheme_specific", "desired_monthly_pension", "Desired Guaranteed Monthly Pension at Age 60", "radio", options=["Rs. 1,000", "Rs. 2,000", "Rs. 3,000", "Rs. 4,000", "Rs. 5,000"]),
            _f("scheme_specific", "non_taxpayer_declaration", "I confirm I am not an income tax payer and hold an active savings account.", "checkbox", required=True),
        ],
    },
    "TG-AASARA-PENSIONS": {
        "form_name": "Telangana Aasara / Cheyutha Pension Prep Form",
        "form_description": "Prepare Telangana domicile, pension category, and supporting certificate details.",
        "fields": [
            *_core_personal_fields(),
            *_core_address_fields(include_cert_no=True),
            _f("income", "annual_family_income", "Annual Family Income (INR)", "number", profile_key="income.annual_family_income", ocr_key="annual_income", ocr_doc_type="income_certificate", validation={"min": 0}),
            _f("scheme_specific", "pension_category", "Social Security Pension Category", "dropdown", options=["Old Age Pension", "Widow Pension", "Persons with Disability (SADAREM)", "Weaver / Toddy Tapper", "Single Woman", "Other Notified Category"]),
            _f("scheme_specific", "supporting_certificate_number", "SADAREM / Category Certificate Number", "text", required=False, ocr_key="certificate_number", ocr_doc_type="disability_certificate"),
            _f("scheme_specific", "telangana_domicile_declaration", "I confirm permanent residence in Telangana and truth of category details.", "checkbox", required=True),
        ],
    },
}


def build_default_form_definition(scheme: Scheme) -> dict[str, Any]:
    """Generate a clean fallback form definition for schemes without an explicit template."""
    fields = [
        *_core_personal_fields(),
        *_core_address_fields(),
        _f("income", "annual_family_income", "Annual Family Income (INR)", "number", required=False, profile_key="income.annual_family_income", ocr_key="annual_income", ocr_doc_type="income_certificate", validation={"min": 0}),
        _f("scheme_specific", "applicant_declaration", f"I have reviewed official guidelines for {scheme.scheme_name}.", "checkbox", required=True),
    ]
    return {
        "form_name": f"{scheme.scheme_name} — Application Preparation Form",
        "form_description": f"Prepared application form based on verified catalog guidelines for {scheme.scheme_name}.",
        "fields": fields,
    }


def _extract_sections_for_fields(fields: list[dict[str, Any]]) -> list[dict[str, Any]]:
    used_keys = {f["section_key"] for f in fields}
    sections = [SECTION_META[k] for k in used_keys if k in SECTION_META]
    sections.sort(key=lambda s: s["order"])
    return sections


def ensure_form_for_scheme(db: Session, scheme: Scheme) -> SchemeApplicationForm:
    """Return existing active form for a scheme, or create it idempotently."""
    repo = ApplicationRepository(db)
    existing = repo.get_form_by_scheme_id(scheme.id)
    if existing:
        return existing

    blueprint = (
        SCHEME_FORM_BLUEPRINTS.get(scheme.scheme_code or "")
        or build_default_form_definition(scheme)
    )
    field_defs = blueprint["fields"]
    sections = _extract_sections_for_fields(field_defs)

    form = SchemeApplicationForm(
        scheme_id=scheme.id,
        form_name=blueprint["form_name"],
        form_description=blueprint["form_description"],
        sections=sections,
        form_version=1,
        is_active=True,
    )
    db.add(form)
    db.flush()

    for idx, f_def in enumerate(field_defs, start=1):
        field_row = SchemeApplicationFormField(
            form_id=form.id,
            section_key=f_def["section_key"],
            field_key=f_def["field_key"],
            field_label=f_def["field_label"],
            field_type=f_def["field_type"],
            is_required=f_def["is_required"],
            description=f_def.get("description"),
            instructions=f_def.get("instructions"),
            options=f_def.get("options"),
            profile_mapping_key=f_def.get("profile_mapping_key"),
            ocr_mapping_key=f_def.get("ocr_mapping_key"),
            ocr_document_type=f_def.get("ocr_document_type"),
            validation_rules=f_def.get("validation_rules"),
            display_order=idx,
        )
        db.add(field_row)

    db.commit()
    return repo.get_form_by_scheme_id(scheme.id) or form


def seed_verified_application_forms(db: Session) -> int:
    """Populate scheme_application_forms idempotently for all active schemes in catalog."""
    scheme_repo = SchemeRepository(db)
    app_repo = ApplicationRepository(db)
    schemes, _ = scheme_repo.list_schemes(active_only=True, limit=100)

    created = 0
    for summary in schemes:
        existing = app_repo.get_form_by_scheme_id(summary.id)
        if existing:
            continue
        scheme = scheme_repo.get_by_id(summary.id)
        if not scheme:
            continue
        ensure_form_for_scheme(db, scheme)
        created += 1

    return created
