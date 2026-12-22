from app.schemas.eligibility_assessment import (
    ConditionEvaluationResult,
    OverallEligibilityResult,
)
from app.services.eligibility_engine import EligibilityEngine


def _rule(**overrides):
    base = {
        "id": "rule-1",
        "criterion_name": "Sample Criterion",
        "criterion_category": "age",
        "profile_field": "personal.age",
        "operator": "GREATER_THAN_OR_EQUAL",
        "expected_value": 18,
        "is_mandatory": True,
        "condition_group": "default",
        "logical_operator": "AND",
        "official_source_url": "https://www.myscheme.gov.in/",
        "verification_status": "verified",
        "rule_version": 1,
    }
    base.update(overrides)
    return base


def test_age_income_location_and_education_criteria_potentially_eligible() -> None:
    rules = [
        _rule(
            id="r1",
            criterion_name="Age Between 18 and 35",
            criterion_category="age",
            profile_field="personal.age",
            operator="BETWEEN",
            expected_value=[18, 35],
            condition_group="age",
        ),
        _rule(
            id="r2",
            criterion_name="Telangana Residency",
            criterion_category="location",
            profile_field="location.state",
            operator="EQUALS",
            expected_value="Telangana",
            condition_group="location",
        ),
        _rule(
            id="r3",
            criterion_name="Annual Family Income Ceiling",
            criterion_category="income",
            profile_field="income.annual_family_income",
            operator="LESS_THAN_OR_EQUAL",
            expected_value=250000,
            condition_group="income",
        ),
        _rule(
            id="r4",
            criterion_name="Higher Education Level",
            criterion_category="education",
            profile_field="education.highest_qualification",
            operator="IN",
            expected_value=["undergraduate", "postgraduate"],
            condition_group="education",
        ),
    ]
    profile = {
        "personal.age": 22,
        "location.state": "Telangana",
        "income.annual_family_income": 180000.0,
        "education.highest_qualification": "undergraduate",
    }

    report = EligibilityEngine.evaluate_scheme(rules=rules, mapped_profile=profile, has_profile=True)
    assert report.overall_result == OverallEligibilityResult.POTENTIALLY_ELIGIBLE.value
    assert len(report.satisfied_conditions) == 4
    assert report.unsatisfied_conditions == []
    assert report.missing_fields == []


def test_not_eligible_when_mandatory_condition_fails() -> None:
    rules = [
        _rule(
            id="r1",
            criterion_name="Telangana State Required",
            criterion_category="location",
            profile_field="location.state",
            operator="EQUALS",
            expected_value="Telangana",
            condition_group="location",
        ),
        _rule(
            id="r2",
            criterion_name="Income Ceiling",
            criterion_category="income",
            profile_field="income.annual_family_income",
            operator="LESS_THAN_OR_EQUAL",
            expected_value=200000,
            condition_group="income",
        ),
    ]
    profile = {
        "location.state": "Karnataka",
        "income.annual_family_income": 150000.0,
    }
    report = EligibilityEngine.evaluate_scheme(rules=rules, mapped_profile=profile, has_profile=True)
    assert report.overall_result == OverallEligibilityResult.NOT_ELIGIBLE.value
    assert "Telangana State Required" in report.unsatisfied_conditions


def test_multiple_and_and_or_condition_groups() -> None:
    rules = [
        _rule(
            id="r1",
            criterion_name="Student Category",
            criterion_category="occupation",
            profile_field="occupation.occupation_category",
            operator="EQUALS",
            expected_value="student",
            condition_group="study_or",
            logical_operator="OR",
        ),
        _rule(
            id="r2",
            criterion_name="Currently Studying Flag",
            criterion_category="education",
            profile_field="education.currently_studying",
            operator="EQUALS",
            expected_value=True,
            condition_group="study_or",
            logical_operator="OR",
        ),
        _rule(
            id="r3",
            criterion_name="Minimum Age 16",
            criterion_category="age",
            profile_field="personal.age",
            operator="GREATER_THAN_OR_EQUAL",
            expected_value=16,
            condition_group="age_and",
            logical_operator="AND",
        ),
    ]
    # Occupation is 'private_employee', but currently_studying is True -> OR group satisfied!
    profile = {
        "occupation.occupation_category": "private_employee",
        "education.currently_studying": True,
        "personal.age": 21,
    }
    report = EligibilityEngine.evaluate_scheme(rules=rules, mapped_profile=profile, has_profile=True)
    assert report.overall_result == OverallEligibilityResult.POTENTIALLY_ELIGIBLE.value

    # If neither OR branch is met -> NOT_ELIGIBLE
    profile_fail = {
        "occupation.occupation_category": "private_employee",
        "education.currently_studying": False,
        "personal.age": 21,
    }
    report_fail = EligibilityEngine.evaluate_scheme(
        rules=rules,
        mapped_profile=profile_fail,
        has_profile=True,
    )
    assert report_fail.overall_result == OverallEligibilityResult.NOT_ELIGIBLE.value


def test_missing_profile_information_returns_needs_more_information() -> None:
    rules = [
        _rule(
            id="r1",
            criterion_name="Telangana Residency",
            criterion_category="location",
            profile_field="location.state",
            operator="EQUALS",
            expected_value="Telangana",
            condition_group="loc",
        ),
        _rule(
            id="r2",
            criterion_name="Annual Family Income Ceiling",
            criterion_category="income",
            profile_field="income.annual_family_income",
            operator="LESS_THAN_OR_EQUAL",
            expected_value=250000,
            condition_group="inc",
        ),
    ]
    profile = {"location.state": "Telangana", "income.annual_family_income": None}
    report = EligibilityEngine.evaluate_scheme(rules=rules, mapped_profile=profile, has_profile=True)
    assert report.overall_result == OverallEligibilityResult.NEEDS_MORE_INFORMATION.value
    assert report.unsatisfied_conditions == []
    assert len(report.missing_fields) == 1
    assert report.missing_fields[0]["profile_field"] == "income.annual_family_income"

    # Also test when citizen has no profile at all
    no_prof_report = EligibilityEngine.evaluate_scheme(
        rules=rules,
        mapped_profile={},
        has_profile=False,
    )
    assert no_prof_report.overall_result == OverallEligibilityResult.NEEDS_MORE_INFORMATION.value
    assert all(ev.evaluation_result == ConditionEvaluationResult.UNKNOWN.value for ev in no_prof_report.evaluations)


def test_unknown_unverified_and_invalid_rules_require_manual_review() -> None:
    # Unmapped scheme-specific field
    unmapped_rule = _rule(
        id="r1",
        criterion_name="SECC 2011 Deprivation Criteria",
        criterion_category="scheme_specific",
        profile_field="scheme_specific.secc_listed",
        operator="EXISTS",
        expected_value=None,
    )
    rep_unmapped = EligibilityEngine.evaluate_scheme(
        rules=[unmapped_rule],
        mapped_profile={"personal.age": 30},
        has_profile=True,
    )
    assert rep_unmapped.overall_result == OverallEligibilityResult.NEEDS_MANUAL_REVIEW.value

    # Invalid operator/expected_value (e.g., BETWEEN with invalid bounds)
    invalid_rule = _rule(
        id="r2",
        criterion_name="Broken Age Range",
        profile_field="personal.age",
        operator="BETWEEN",
        expected_value=[50, 10],  # min > max
    )
    rep_invalid = EligibilityEngine.evaluate_scheme(
        rules=[invalid_rule],
        mapped_profile={"personal.age": 30},
        has_profile=True,
    )
    assert rep_invalid.overall_result == OverallEligibilityResult.NEEDS_MANUAL_REVIEW.value
    assert rep_invalid.evaluations[0].evaluation_result == ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value

    # Unverified rule status
    unverified_rule = _rule(
        id="r3",
        criterion_name="Unverified Income Rule",
        verification_status="needs_review",
    )
    rep_unverified = EligibilityEngine.evaluate_scheme(
        rules=[unverified_rule],
        mapped_profile={"personal.age": 30},
        has_profile=True,
    )
    assert rep_unverified.overall_result == OverallEligibilityResult.NEEDS_MANUAL_REVIEW.value

    # Empty rules
    rep_empty = EligibilityEngine.evaluate_scheme(rules=[], mapped_profile={}, has_profile=True)
    assert rep_empty.overall_result == OverallEligibilityResult.NEEDS_MANUAL_REVIEW.value
