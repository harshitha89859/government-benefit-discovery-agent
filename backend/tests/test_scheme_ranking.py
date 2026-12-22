from app.agents.tools.scheme_tools import filter_by_category, filter_by_location, rank_schemes


SAMPLE_SCHEMES = [
    {
        "scheme_id": "1",
        "scheme_name": "Telangana ePASS Post-Matric Scholarship",
        "description": "Tuition fee reimbursement for Telangana undergraduate and postgraduate students.",
        "department": "Government of Telangana",
        "scheme_level": "state",
        "applicable_state": "Telangana",
        "category": "Education",
        "target_beneficiaries": "Undergraduate students in Telangana",
        "benefits": "Tuition fee and maintenance allowance",
        "eligibility_summary": "Telangana domicile students",
        "occupation_conditions": "Student",
        "education_conditions": "Undergraduate",
        "verification_status": "verified",
    },
    {
        "scheme_id": "2",
        "scheme_name": "PM-KISAN",
        "description": "Income support for landholding farmer families.",
        "department": "Ministry of Agriculture",
        "scheme_level": "central",
        "applicable_state": None,
        "category": "Agriculture",
        "target_beneficiaries": "Farmer families",
        "benefits": "Rs 6000 per year",
        "eligibility_summary": "Landholding farmers",
        "occupation_conditions": "Farmer",
        "education_conditions": None,
        "verification_status": "verified",
    },
    {
        "scheme_id": "3",
        "scheme_name": "Other State Farmer Scheme",
        "description": "State scheme outside Telangana.",
        "department": "State Dept",
        "scheme_level": "state",
        "applicable_state": "Maharashtra",
        "category": "Agriculture",
        "target_beneficiaries": "Farmers",
        "benefits": "Crop grant",
        "eligibility_summary": "Maharashtra farmers",
        "occupation_conditions": "Farmer",
        "education_conditions": None,
        "verification_status": "verified",
    },
]


def test_location_and_category_filters() -> None:
    tg_schemes = filter_by_location(SAMPLE_SCHEMES, "Telangana")
    names = [s["scheme_name"] for s in tg_schemes]
    assert "Telangana ePASS Post-Matric Scholarship" in names
    assert "PM-KISAN" in names
    assert "Other State Farmer Scheme" not in names

    edu_schemes = filter_by_category(tg_schemes, ["Education"])
    assert len(edu_schemes) == 1
    assert edu_schemes[0]["scheme_id"] == "1"


def test_transparent_scheme_ranking_prioritizes_relevant_match() -> None:
    ranked = rank_schemes(
        schemes=SAMPLE_SCHEMES[:2],
        citizen_context={
            "state": "Telangana",
            "occupation_category": "student",
            "highest_qualification": "undergraduate",
            "currently_studying": True,
        },
        intent_summary={
            "detected_categories": ["Education"],
            "selected_categories": ["Education"],
            "target_state": "Telangana",
            "benefit_types": ["scholarship"],
            "search_query": "undergraduate student scholarship Telangana",
        },
        retrieved_chunks=[
            {"metadata": {"scheme_id": "1"}, "similarity": 0.91},
            {"metadata": {"scheme_id": "2"}, "similarity": 0.20},
        ],
        top_k=2,
    )
    assert ranked[0]["scheme_id"] == "1"
    signals = ranked[0]["ranking_signals"]
    assert signals["location_relevance"] == 1.0
    assert signals["education_relevance"] >= 0.9
    assert signals["overall_score"] > ranked[1]["ranking_signals"]["overall_score"]
