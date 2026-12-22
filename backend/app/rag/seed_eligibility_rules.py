"""Seed verified initial eligibility criteria for the official schemes catalog."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.eligibility_rule import SchemeEligibilityRule
from app.repositories.eligibility_rule_repository import EligibilityRuleRepository
from app.repositories.scheme_repository import SchemeRepository

VERIFIED_RULES_BY_CODE: dict[str, list[dict]] = {
    "CENTRAL-PM-KISAN": [
        {
            "criterion_name": "Farmer Occupation Category",
            "criterion_description": "Applicant must belong to a landholding farmer family.",
            "criterion_category": "occupation",
            "profile_field": "occupation.occupation_category",
            "operator": "EQUALS",
            "expected_value": "farmer",
            "is_mandatory": True,
            "condition_group": "occupation",
            "logical_operator": "AND",
            "official_source_url": "https://pmkisan.gov.in/",
            "verification_status": "verified",
        },
        {
            "criterion_name": "Indian State Residency Provided",
            "criterion_description": "State of residence is needed for state nodal land record verification.",
            "criterion_category": "location",
            "profile_field": "location.state",
            "operator": "EXISTS",
            "expected_value": None,
            "is_mandatory": True,
            "condition_group": "location",
            "logical_operator": "AND",
            "official_source_url": "https://pmkisan.gov.in/",
            "verification_status": "verified",
        },
    ],
    "TG-EPASS-SCHOLARSHIP": [
        {
            "criterion_name": "Telangana State Residence",
            "criterion_description": "Applicant must reside in Telangana.",
            "criterion_category": "location",
            "profile_field": "location.state",
            "operator": "EQUALS",
            "expected_value": "Telangana",
            "is_mandatory": True,
            "condition_group": "location",
            "logical_operator": "AND",
            "official_source_url": "https://telanganaepass.cgg.gov.in/",
            "verification_status": "verified",
        },
        {
            "criterion_name": "Student Occupation",
            "criterion_description": "Citizen is categorized as a student.",
            "criterion_category": "education",
            "profile_field": "occupation.occupation_category",
            "operator": "EQUALS",
            "expected_value": "student",
            "is_mandatory": True,
            "condition_group": "study_status",
            "logical_operator": "OR",
            "official_source_url": "https://telanganaepass.cgg.gov.in/",
            "verification_status": "verified",
        },
        {
            "criterion_name": "Currently Studying",
            "criterion_description": "Citizen is currently enrolled in an academic course.",
            "criterion_category": "education",
            "profile_field": "education.currently_studying",
            "operator": "EQUALS",
            "expected_value": True,
            "is_mandatory": True,
            "condition_group": "study_status",
            "logical_operator": "OR",
            "official_source_url": "https://telanganaepass.cgg.gov.in/",
            "verification_status": "verified",
        },
        {
            "criterion_name": "Post-Matric Qualification Level",
            "criterion_description": "Enrolled at intermediate/diploma/undergraduate/postgraduate/doctoral level.",
            "criterion_category": "education",
            "profile_field": "education.highest_qualification",
            "operator": "IN",
            "expected_value": [
                "intermediate_higher_secondary",
                "diploma",
                "undergraduate",
                "postgraduate",
                "doctoral_degree",
            ],
            "is_mandatory": True,
            "condition_group": "qualification",
            "logical_operator": "AND",
            "official_source_url": "https://telanganaepass.cgg.gov.in/",
            "verification_status": "verified",
        },
        {
            "criterion_name": "Annual Family Income Declared",
            "criterion_description": "Annual family income is required to verify category-specific income ceiling.",
            "criterion_category": "income",
            "profile_field": "income.annual_family_income",
            "operator": "EXISTS",
            "expected_value": None,
            "is_mandatory": True,
            "condition_group": "income",
            "logical_operator": "AND",
            "official_source_url": "https://telanganaepass.cgg.gov.in/",
            "verification_status": "verified",
        },
    ],
    "CENTRAL-PMMY-MUDRA": [
        {
            "criterion_name": "Minimum Applicant Age (18+)",
            "criterion_description": "Applicant must be at least 18 years old.",
            "criterion_category": "age",
            "profile_field": "personal.age",
            "operator": "GREATER_THAN_OR_EQUAL",
            "expected_value": 18,
            "is_mandatory": True,
            "condition_group": "age",
            "logical_operator": "AND",
            "official_source_url": "https://www.mudra.org.in/",
            "verification_status": "verified",
        },
        {
            "criterion_name": "Eligible Enterprise / Self-Employed Occupation",
            "criterion_description": "Non-farm micro-enterprise, business owner, self-employed, or allied worker.",
            "criterion_category": "occupation",
            "profile_field": "occupation.occupation_category",
            "operator": "IN",
            "expected_value": ["business_owner", "self_employed", "farmer", "daily_wage_worker"],
            "is_mandatory": True,
            "condition_group": "occupation",
            "logical_operator": "AND",
            "official_source_url": "https://www.mudra.org.in/",
            "verification_status": "verified",
        },
    ],
    "CENTRAL-ATAL-PENSION": [
        {
            "criterion_name": "Age Between 18 and 40 Years",
            "criterion_description": "Subscriber must be between 18 and 40 years of age at joining.",
            "criterion_category": "age",
            "profile_field": "personal.age",
            "operator": "BETWEEN",
            "expected_value": [18, 40],
            "is_mandatory": True,
            "condition_group": "age",
            "logical_operator": "AND",
            "official_source_url": "https://www.npscra.nsdl.co.in/",
            "verification_status": "verified",
        },
    ],
    "CENTRAL-PM-VISHWAKARMA": [
        {
            "criterion_name": "Minimum Artisan Age (18+)",
            "criterion_description": "Artisan must be at least 18 years old on registration date.",
            "criterion_category": "age",
            "profile_field": "personal.age",
            "operator": "GREATER_THAN_OR_EQUAL",
            "expected_value": 18,
            "is_mandatory": True,
            "condition_group": "age",
            "logical_operator": "AND",
            "official_source_url": "https://pmvishwakarma.gov.in/",
            "verification_status": "verified",
        },
        {
            "criterion_name": "Self-Employed or Artisan Occupation",
            "criterion_description": "Applicant works on self-employment basis in traditional craft/trade.",
            "criterion_category": "occupation",
            "profile_field": "occupation.occupation_category",
            "operator": "IN",
            "expected_value": ["self_employed", "daily_wage_worker"],
            "is_mandatory": True,
            "condition_group": "occupation",
            "logical_operator": "AND",
            "official_source_url": "https://pmvishwakarma.gov.in/",
            "verification_status": "verified",
        },
    ],
    "TG-RYTHU-INVESTMENT": [
        {
            "criterion_name": "Telangana State Residence",
            "criterion_description": "Applicant must hold agricultural land in Telangana.",
            "criterion_category": "location",
            "profile_field": "location.state",
            "operator": "EQUALS",
            "expected_value": "Telangana",
            "is_mandatory": True,
            "condition_group": "location",
            "logical_operator": "AND",
            "official_source_url": "https://rythubandhu.telangana.gov.in/",
            "verification_status": "verified",
        },
        {
            "criterion_name": "Current Seasonal Guidelines Verification",
            "criterion_description": "Verify current state landholding extent and seasonal Rythu Bharosa criteria.",
            "criterion_category": "scheme_specific",
            "profile_field": "scheme_specific.rythu_bharosa_guidelines",
            "operator": "EXISTS",
            "expected_value": None,
            "is_mandatory": True,
            "condition_group": "portal_check",
            "logical_operator": "AND",
            "official_source_url": "https://rythubandhu.telangana.gov.in/",
            "verification_status": "needs_review",
        },
    ],
}


def seed_verified_eligibility_rules(db: Session) -> int:
    """Idempotently populate structured eligibility rules for seeded official schemes."""
    scheme_repo = SchemeRepository(db)
    rule_repo = EligibilityRuleRepository(db)
    created_count = 0
    now = datetime.now(timezone.utc)

    for scheme_code, rules_data in VERIFIED_RULES_BY_CODE.items():
        scheme = scheme_repo.get_by_code(scheme_code)
        if not scheme:
            continue

        existing = rule_repo.list_by_scheme(scheme.id)
        existing_names = {r.criterion_name.lower() for r in existing}

        for r_data in rules_data:
            if r_data["criterion_name"].lower() in existing_names:
                continue
            rule = SchemeEligibilityRule(
                scheme_id=scheme.id,
                criterion_name=r_data["criterion_name"],
                criterion_description=r_data.get("criterion_description"),
                criterion_category=r_data["criterion_category"],
                profile_field=r_data["profile_field"],
                operator=r_data["operator"],
                expected_value=r_data.get("expected_value"),
                is_mandatory=r_data.get("is_mandatory", True),
                condition_group=r_data.get("condition_group", "default"),
                logical_operator=r_data.get("logical_operator", "AND"),
                official_source_url=r_data["official_source_url"],
                verification_status=r_data["verification_status"],
                last_verified_at=now if r_data["verification_status"] == "verified" else None,
                rule_version=1,
            )
            db.add(rule)
            created_count += 1

    db.commit()
    return created_count
