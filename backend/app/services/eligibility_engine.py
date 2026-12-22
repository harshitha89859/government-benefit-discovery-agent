from dataclasses import dataclass
from typing import Any

from app.schemas.eligibility_assessment import (
    ConditionEvaluationResult,
    OverallEligibilityResult,
)
from app.schemas.eligibility_rule import (
    LogicalOperator,
    RuleOperator,
    validate_operator_expected_value,
)

SUPPORTED_PROFILE_FIELDS: dict[str, str] = {
    "personal.age": "Age (calculated from Date of Birth)",
    "personal.gender": "Gender",
    "personal.marital_status": "Marital Status",
    "location.state": "State of Residence",
    "location.district": "District of Residence",
    "location.pincode": "Residential PIN Code",
    "education.highest_qualification": "Highest Educational Qualification",
    "education.current_education_status": "Current Education Status",
    "education.currently_studying": "Currently Studying status",
    "education.completion_year": "Education Completion Year",
    "occupation.occupation_category": "Occupation Category",
    "occupation.occupation": "Current Occupation",
    "occupation.employment_status": "Employment Status",
    "occupation.monthly_income": "Monthly Income (INR)",
    "income.annual_personal_income": "Annual Personal Income (INR)",
    "income.annual_family_income": "Annual Family Income (INR)",
    "income.income_category": "Income Category",
    "income.income_source": "Primary Income Source",
    "income.income_disclosure_status": "Income Disclosure Preference",
    "family.member_count": "Family Member Count",
    "family.dependent_count": "Dependent Family Members",
}


@dataclass
class CriterionEvaluation:
    criterion_id: str | None
    criterion_name: str
    criterion_category: str
    profile_field: str
    actual_value: Any
    expected_value: Any
    operator: str
    is_mandatory: bool
    condition_group: str
    logical_operator: str
    evaluation_result: str
    explanation: str
    source_url: str


@dataclass
class EngineEvaluationReport:
    overall_result: str
    rule_version: int
    evaluations: list[CriterionEvaluation]
    satisfied_conditions: list[str]
    unsatisfied_conditions: list[str]
    missing_fields: list[dict[str, str]]
    manual_review_conditions: list[str]


def extract_mapped_profile_data(structured_profile: Any | None) -> dict[str, Any]:
    """Flatten Module 2 structured profile into safe, non-PII rule-mappable key-values."""
    if structured_profile is None:
        return {}

    income_disclosed = structured_profile.income.income_disclosure_status
    prefer_not = income_disclosed == "prefer_not_to_disclose"

    return {
        "personal.age": structured_profile.personal.age,
        "personal.gender": structured_profile.personal.gender,
        "personal.marital_status": structured_profile.personal.marital_status,
        "location.state": structured_profile.location.state,
        "location.district": structured_profile.location.district,
        "location.pincode": structured_profile.location.pincode,
        "education.highest_qualification": structured_profile.education.highest_qualification,
        "education.current_education_status": structured_profile.education.current_education_status,
        "education.currently_studying": structured_profile.education.currently_studying,
        "education.completion_year": structured_profile.education.completion_year,
        "occupation.occupation_category": structured_profile.occupation.occupation_category,
        "occupation.occupation": structured_profile.occupation.occupation,
        "occupation.employment_status": structured_profile.occupation.employment_status,
        "occupation.monthly_income": (
            float(structured_profile.occupation.monthly_income)
            if structured_profile.occupation.monthly_income is not None and not prefer_not
            else None
        ),
        "income.annual_personal_income": (
            float(structured_profile.income.annual_personal_income)
            if structured_profile.income.annual_personal_income is not None and not prefer_not
            else None
        ),
        "income.annual_family_income": (
            float(structured_profile.income.annual_family_income)
            if structured_profile.income.annual_family_income is not None and not prefer_not
            else None
        ),
        "income.income_category": (
            None if prefer_not else structured_profile.income.income_category
        ),
        "income.income_source": (
            None if prefer_not else structured_profile.income.income_source
        ),
        "income.income_disclosure_status": income_disclosed,
        "family.member_count": structured_profile.family.member_count,
        "family.dependent_count": structured_profile.family.dependent_count,
    }


def _normalize_scalar(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip().lower()
    return value


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _format_expected(operator: str, expected_value: Any) -> str:
    if operator == RuleOperator.BETWEEN.value and isinstance(expected_value, list) and len(expected_value) == 2:
        return f"between {expected_value[0]} and {expected_value[1]}"
    if operator in {RuleOperator.IN.value, RuleOperator.NOT_IN.value} and isinstance(expected_value, list):
        return f"{operator.lower().replace('_', ' ')} [{', '.join(str(x) for x in expected_value)}]"
    if operator in {RuleOperator.EXISTS.value, RuleOperator.NOT_EXISTS.value}:
        return operator.lower().replace("_", " ")
    return f"{operator.lower().replace('_', ' ')} {expected_value}"


class EligibilityEngine:
    """
    Deterministic rule-based eligibility evaluator.

    Never uses LLMs for condition outcomes, never guesses missing profile values,
    and never treats missing information as NOT_SATISFIED.
    """

    @staticmethod
    def evaluate_single_rule(
        rule: dict[str, Any],
        mapped_profile: dict[str, Any],
        has_profile: bool,
    ) -> CriterionEvaluation:
        criterion_id = str(rule["id"]) if rule.get("id") else None
        criterion_name = str(rule["criterion_name"])
        category = str(rule["criterion_category"])
        profile_field = str(rule["profile_field"])
        op_raw = str(rule["operator"]).upper()
        expected = rule.get("expected_value")
        is_mandatory = bool(rule.get("is_mandatory", True))
        group = str(rule.get("condition_group") or "default")
        logical_op = str(rule.get("logical_operator") or LogicalOperator.AND.value).upper()
        ver_status = str(rule.get("verification_status") or "needs_review").lower()
        source_url = str(rule.get("official_source_url") or "")

        actual = mapped_profile.get(profile_field)

        # 1. Check rule validity & verification status
        try:
            op_enum = RuleOperator(op_raw)
            validate_operator_expected_value(op_enum, expected)
        except Exception as exc:
            return CriterionEvaluation(
                criterion_id=criterion_id,
                criterion_name=criterion_name,
                criterion_category=category,
                profile_field=profile_field,
                actual_value=actual,
                expected_value=expected,
                operator=op_raw,
                is_mandatory=is_mandatory,
                condition_group=group,
                logical_operator=logical_op,
                evaluation_result=ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value,
                explanation=f"Rule configuration cannot be reliably evaluated ({exc}).",
                source_url=source_url,
            )

        if ver_status != "verified":
            return CriterionEvaluation(
                criterion_id=criterion_id,
                criterion_name=criterion_name,
                criterion_category=category,
                profile_field=profile_field,
                actual_value=actual,
                expected_value=expected,
                operator=op_raw,
                is_mandatory=is_mandatory,
                condition_group=group,
                logical_operator=logical_op,
                evaluation_result=ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value,
                explanation=(
                    "Published official rule requires manual verification on the government portal "
                    f"(status: {ver_status})."
                ),
                source_url=source_url,
            )

        if profile_field not in SUPPORTED_PROFILE_FIELDS:
            return CriterionEvaluation(
                criterion_id=criterion_id,
                criterion_name=criterion_name,
                criterion_category=category,
                profile_field=profile_field,
                actual_value=None,
                expected_value=expected,
                operator=op_raw,
                is_mandatory=is_mandatory,
                condition_group=group,
                logical_operator=logical_op,
                evaluation_result=ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value,
                explanation=(
                    f"Scheme-specific condition ({criterion_name}) cannot be verified from standard "
                    "citizen profile fields and requires official portal verification."
                ),
                source_url=source_url,
            )

        # 2. Check missing citizen data
        if not has_profile or (actual is None and op_enum not in {RuleOperator.EXISTS, RuleOperator.NOT_EXISTS}):
            friendly_field = SUPPORTED_PROFILE_FIELDS.get(profile_field, profile_field)
            return CriterionEvaluation(
                criterion_id=criterion_id,
                criterion_name=criterion_name,
                criterion_category=category,
                profile_field=profile_field,
                actual_value="Not provided",
                expected_value=expected,
                operator=op_raw,
                is_mandatory=is_mandatory,
                condition_group=group,
                logical_operator=logical_op,
                evaluation_result=ConditionEvaluationResult.UNKNOWN.value,
                explanation=f"{friendly_field} is not provided in your citizen profile.",
                source_url=source_url,
            )

        if not has_profile and op_enum in {RuleOperator.EXISTS, RuleOperator.NOT_EXISTS}:
            friendly_field = SUPPORTED_PROFILE_FIELDS.get(profile_field, profile_field)
            return CriterionEvaluation(
                criterion_id=criterion_id,
                criterion_name=criterion_name,
                criterion_category=category,
                profile_field=profile_field,
                actual_value="Not provided",
                expected_value=expected,
                operator=op_raw,
                is_mandatory=is_mandatory,
                condition_group=group,
                logical_operator=logical_op,
                evaluation_result=ConditionEvaluationResult.UNKNOWN.value,
                explanation=f"Citizen profile is incomplete; {friendly_field} is required.",
                source_url=source_url,
            )

        # For EXISTS on a missing optional profile field, treat missing as UNKNOWN so citizen is prompted
        if op_enum == RuleOperator.EXISTS and (actual is None or actual == ""):
            friendly_field = SUPPORTED_PROFILE_FIELDS.get(profile_field, profile_field)
            return CriterionEvaluation(
                criterion_id=criterion_id,
                criterion_name=criterion_name,
                criterion_category=category,
                profile_field=profile_field,
                actual_value="Not provided",
                expected_value=expected,
                operator=op_raw,
                is_mandatory=is_mandatory,
                condition_group=group,
                logical_operator=logical_op,
                evaluation_result=ConditionEvaluationResult.UNKNOWN.value,
                explanation=f"{friendly_field} is missing and needed to evaluate {criterion_name}.",
                source_url=source_url,
            )

        # 3. Deterministic operator evaluation
        passed = False
        if op_enum == RuleOperator.EXISTS:
            passed = actual is not None and actual != ""
        elif op_enum == RuleOperator.NOT_EXISTS:
            passed = actual is None or actual == ""
        elif op_enum == RuleOperator.EQUALS:
            a_num, e_num = _to_float(actual), _to_float(expected)
            if a_num is not None and e_num is not None:
                passed = a_num == e_num
            else:
                passed = _normalize_scalar(actual) == _normalize_scalar(expected)
        elif op_enum == RuleOperator.NOT_EQUALS:
            a_num, e_num = _to_float(actual), _to_float(expected)
            if a_num is not None and e_num is not None:
                passed = a_num != e_num
            else:
                passed = _normalize_scalar(actual) != _normalize_scalar(expected)
        elif op_enum in {
            RuleOperator.GREATER_THAN,
            RuleOperator.GREATER_THAN_OR_EQUAL,
            RuleOperator.LESS_THAN,
            RuleOperator.LESS_THAN_OR_EQUAL,
        }:
            a_num, e_num = _to_float(actual), _to_float(expected)
            if a_num is None or e_num is None:
                return CriterionEvaluation(
                    criterion_id=criterion_id,
                    criterion_name=criterion_name,
                    criterion_category=category,
                    profile_field=profile_field,
                    actual_value=actual,
                    expected_value=expected,
                    operator=op_raw,
                    is_mandatory=is_mandatory,
                    condition_group=group,
                    logical_operator=logical_op,
                    evaluation_result=ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value,
                    explanation=f"Numeric comparison unavailable for citizen value '{actual}'.",
                    source_url=source_url,
                )
            if op_enum == RuleOperator.GREATER_THAN:
                passed = a_num > e_num
            elif op_enum == RuleOperator.GREATER_THAN_OR_EQUAL:
                passed = a_num >= e_num
            elif op_enum == RuleOperator.LESS_THAN:
                passed = a_num < e_num
            else:
                passed = a_num <= e_num
        elif op_enum == RuleOperator.BETWEEN:
            a_num = _to_float(actual)
            if a_num is None:
                return CriterionEvaluation(
                    criterion_id=criterion_id,
                    criterion_name=criterion_name,
                    criterion_category=category,
                    profile_field=profile_field,
                    actual_value=actual,
                    expected_value=expected,
                    operator=op_raw,
                    is_mandatory=is_mandatory,
                    condition_group=group,
                    logical_operator=logical_op,
                    evaluation_result=ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value,
                    explanation=f"Range check unavailable for value '{actual}'.",
                    source_url=source_url,
                )
            passed = float(expected[0]) <= a_num <= float(expected[1])
        elif op_enum == RuleOperator.IN:
            normalized_list = [_normalize_scalar(item) for item in expected]
            passed = _normalize_scalar(actual) in normalized_list
        elif op_enum == RuleOperator.NOT_IN:
            normalized_list = [_normalize_scalar(item) for item in expected]
            passed = _normalize_scalar(actual) not in normalized_list

        result_enum = (
            ConditionEvaluationResult.SATISFIED.value
            if passed
            else ConditionEvaluationResult.NOT_SATISFIED.value
        )
        expected_desc = _format_expected(op_raw, expected)
        explanation = (
            f"{criterion_name} is satisfied (your value: {actual}; required: {expected_desc})."
            if passed
            else f"{criterion_name} is not satisfied (your value: {actual}; required: {expected_desc})."
        )

        return CriterionEvaluation(
            criterion_id=criterion_id,
            criterion_name=criterion_name,
            criterion_category=category,
            profile_field=profile_field,
            actual_value=actual,
            expected_value=expected,
            operator=op_raw,
            is_mandatory=is_mandatory,
            condition_group=group,
            logical_operator=logical_op,
            evaluation_result=result_enum,
            explanation=explanation,
            source_url=source_url,
        )

    @classmethod
    def evaluate_scheme(
        cls,
        *,
        rules: list[dict[str, Any]],
        mapped_profile: dict[str, Any],
        has_profile: bool,
    ) -> EngineEvaluationReport:
        if not rules:
            return EngineEvaluationReport(
                overall_result=OverallEligibilityResult.NEEDS_MANUAL_REVIEW.value,
                rule_version=1,
                evaluations=[],
                satisfied_conditions=[],
                unsatisfied_conditions=[],
                missing_fields=[],
                manual_review_conditions=[
                    "No verified machine-readable eligibility rules have been published for this scheme yet."
                ],
            )

        max_version = max(int(r.get("rule_version") or 1) for r in rules)
        evaluations = [
            cls.evaluate_single_rule(rule, mapped_profile, has_profile)
            for rule in rules
        ]

        satisfied: list[str] = []
        unsatisfied: list[str] = []
        missing_fields: list[dict[str, str]] = []
        seen_missing_keys: set[str] = set()
        manual_review: list[str] = []

        # Organize into condition groups for AND / OR evaluation
        groups: dict[str, list[CriterionEvaluation]] = {}
        for ev in evaluations:
            groups.setdefault(ev.condition_group, []).append(ev)

            if ev.evaluation_result == ConditionEvaluationResult.SATISFIED.value:
                satisfied.append(ev.criterion_name)
            elif ev.evaluation_result == ConditionEvaluationResult.NOT_SATISFIED.value:
                unsatisfied.append(ev.criterion_name)
            elif ev.evaluation_result == ConditionEvaluationResult.UNKNOWN.value:
                if ev.profile_field not in seen_missing_keys:
                    seen_missing_keys.add(ev.profile_field)
                    label = SUPPORTED_PROFILE_FIELDS.get(ev.profile_field, ev.profile_field)
                    missing_fields.append(
                        {
                            "profile_field": ev.profile_field,
                            "criterion_name": ev.criterion_name,
                            "prompt": f"Provide your {label} in Citizen Profile to evaluate '{ev.criterion_name}'.",
                        }
                    )
            elif ev.evaluation_result == ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value:
                manual_review.append(ev.criterion_name)

        mandatory_group_outcomes: list[str] = []
        for group_name, group_evals in groups.items():
            mandatory_evals = [e for e in group_evals if e.is_mandatory]
            if not mandatory_evals:
                continue

            is_or_group = any(e.logical_operator == LogicalOperator.OR.value for e in mandatory_evals)
            statuses = [e.evaluation_result for e in mandatory_evals]

            if is_or_group:
                if ConditionEvaluationResult.SATISFIED.value in statuses:
                    group_outcome = ConditionEvaluationResult.SATISFIED.value
                elif ConditionEvaluationResult.UNKNOWN.value in statuses:
                    group_outcome = ConditionEvaluationResult.UNKNOWN.value
                elif ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value in statuses:
                    group_outcome = ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value
                else:
                    group_outcome = ConditionEvaluationResult.NOT_SATISFIED.value
            else:
                if ConditionEvaluationResult.NOT_SATISFIED.value in statuses:
                    group_outcome = ConditionEvaluationResult.NOT_SATISFIED.value
                elif ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value in statuses:
                    group_outcome = ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value
                elif ConditionEvaluationResult.UNKNOWN.value in statuses:
                    group_outcome = ConditionEvaluationResult.UNKNOWN.value
                else:
                    group_outcome = ConditionEvaluationResult.SATISFIED.value

            mandatory_group_outcomes.append(group_outcome)

        # Determine deterministic overall result
        if ConditionEvaluationResult.NOT_SATISFIED.value in mandatory_group_outcomes:
            overall = OverallEligibilityResult.NOT_ELIGIBLE.value
        elif ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value in mandatory_group_outcomes:
            overall = OverallEligibilityResult.NEEDS_MANUAL_REVIEW.value
        elif ConditionEvaluationResult.UNKNOWN.value in mandatory_group_outcomes:
            overall = OverallEligibilityResult.NEEDS_MORE_INFORMATION.value
        else:
            overall = OverallEligibilityResult.POTENTIALLY_ELIGIBLE.value

        return EngineEvaluationReport(
            overall_result=overall,
            rule_version=max_version,
            evaluations=evaluations,
            satisfied_conditions=satisfied,
            unsatisfied_conditions=unsatisfied,
            missing_fields=missing_fields,
            manual_review_conditions=manual_review,
        )
