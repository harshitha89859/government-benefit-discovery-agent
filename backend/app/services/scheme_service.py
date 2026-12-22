from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.scheme import Scheme
from app.models.user import User
from app.repositories.eligibility_rule_repository import EligibilityRuleRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.scheme_repository import SchemeRepository
from app.repositories.user_repository import UserRepository
from app.schemas.eligibility_assessment import ConditionEvaluationResult
from app.schemas.scheme import (
    EligibleSchemeItemResponse,
    EligibleSchemesResponse,
    SchemeCategoryResponse,
    SchemeDetailResponse,
    SchemeListResponse,
    SchemeSummaryResponse,
)
from app.services.eligibility_engine import EligibilityEngine, extract_mapped_profile_data
from app.services.profile_service import ProfileService

OCCUPATION_KEYWORDS: dict[str, tuple[str, ...]] = {
    "student": ("student", "scholarship", "post-matric", "currently studying"),
    "farmer": ("farmer", "kisan", "landholding", "cultivator", "agricultural", "rythu"),
    "self_employed": (
        "self-employed",
        "self employed",
        "artisan",
        "entrepreneur",
        "micro-enterprise",
        "craftsperson",
        "unorganized",
    ),
    "business_owner": (
        "business owner",
        "micro-enterprise",
        "entrepreneur",
        "self-employed",
        "self employed",
    ),
    "daily_wage_worker": (
        "daily wage",
        "unorganized",
        "artisan",
        "craftsperson",
        "secc",
    ),
    "unemployed": ("unemployed", "vulnerable", "secc"),
    "government_employee": ("government employee",),
    "private_employee": ("private employee",),
    "homemaker": ("homemaker", "single women", "women", "maternity"),
    "retired": ("senior citizen", "pension", "elderly"),
}


class SchemeService:
    """Service layer for browsing and retrieving verified government schemes."""

    def __init__(self, scheme_repo: SchemeRepository) -> None:
        self.scheme_repo = scheme_repo

    def list_categories(self) -> list[SchemeCategoryResponse]:
        categories = self.scheme_repo.list_categories()
        return [SchemeCategoryResponse.model_validate(cat) for cat in categories]

    def list_schemes(
        self,
        *,
        category: str | None = None,
        state: str | None = None,
        scheme_level: str | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> SchemeListResponse:
        items, total = self.scheme_repo.list_schemes(
            category=category,
            state=state,
            scheme_level=scheme_level,
            search=search,
            limit=limit,
            offset=offset,
        )
        return SchemeListResponse(
            items=[SchemeSummaryResponse.model_validate(s) for s in items],
            total=total,
        )

    def _evaluate_scheme_for_occupation(
        self,
        *,
        scheme: Scheme,
        rules: list,
        occ_cat: str,
        occ_text: str,
        mapped_profile: dict,
        has_profile: bool,
    ) -> tuple[bool, str, str]:
        """Return (is_eligible, match_kind, match_reason) for a scheme given occupation & profile."""
        matched_occ_rule = False
        for rule in rules:
            if (rule.verification_status or "").lower() != "verified":
                continue
            rule_dict = {
                "id": rule.id,
                "criterion_name": rule.criterion_name,
                "criterion_category": rule.criterion_category,
                "profile_field": rule.profile_field,
                "operator": rule.operator,
                "expected_value": rule.expected_value,
                "is_mandatory": rule.is_mandatory,
                "condition_group": rule.condition_group,
                "logical_operator": rule.logical_operator,
                "verification_status": rule.verification_status,
                "official_source_url": rule.official_source_url,
            }
            ev = EligibilityEngine.evaluate_single_rule(
                rule_dict,
                mapped_profile,
                has_profile=has_profile or bool(occ_cat),
            )
            is_occ_rule = (
                rule.criterion_category == "occupation"
                or rule.profile_field == "occupation.occupation_category"
            )
            if rule.is_mandatory and ev.evaluation_result == ConditionEvaluationResult.NOT_SATISFIED.value:
                if is_occ_rule or has_profile:
                    return False, "", ""
            if is_occ_rule and ev.evaluation_result == ConditionEvaluationResult.SATISFIED.value:
                matched_occ_rule = True

        occ_cond = (scheme.occupation_conditions or "").strip().lower()
        beneficiaries_lower = (scheme.target_beneficiaries or "").lower()
        summary_lower = (scheme.eligibility_summary or "").lower()

        if not occ_cat:
            if matched_occ_rule:
                return True, "occupation_match", "Matches your citizen profile criteria."
            return True, "general_eligible", "Open to eligible citizens."

        occ_label = occ_cat.replace("_", " ").title()
        if matched_occ_rule:
            return True, "occupation_match", f"Eligible for {occ_label} occupation role."

        keywords = OCCUPATION_KEYWORDS.get(occ_cat, (occ_cat.replace("_", " "),))
        searchable = " ".join(part for part in (occ_cond, beneficiaries_lower, summary_lower) if part)
        if any(kw in searchable for kw in keywords) or (
            occ_text and len(occ_text.strip()) >= 3 and occ_text.strip().lower() in searchable
        ):
            return True, "occupation_match", f"Matches {occ_label} occupation criteria."

        # If scheme specifies occupation_conditions (e.g. Student, Self-employed artisan, elderly/weaver)
        # and none matched the selected occupation, it is NOT eligible for this occupation.
        if occ_cond:
            return False, "", ""

        # Specialized target-group schemes without occupation_conditions (e.g. girl child below 10,
        # urban housing) should not be surfaced as occupation-eligible for specific roles like farmer/student.
        if occ_cat != "other":
            return False, "", ""

        return True, "general_eligible", "Open across occupation roles (subject to general criteria)."

    def list_eligible_schemes_by_occupation(
        self,
        *,
        db: Session,
        user: User,
        occupation_category: str | None = None,
        state: str | None = None,
        category: str | None = None,
    ) -> EligibleSchemesResponse:
        """Return active verified schemes eligible for the citizen's occupation role."""
        structured_profile = ProfileService(
            ProfileRepository(db),
            UserRepository(db),
        ).get_structured_profile_for_user(user.id)
        eff_occ_cat = (
            (
                occupation_category
                or (
                    structured_profile.occupation.occupation_category
                    if structured_profile
                    else None
                )
                or ""
            )
            .strip()
            .lower()
        )
        eff_occ_text = (
            structured_profile.occupation.occupation if structured_profile else None
        ) or ""
        eff_state = (
            state
            if state is not None
            else (structured_profile.location.state if structured_profile else None)
        )

        mapped_profile = (
            extract_mapped_profile_data(structured_profile)
            if structured_profile
            else {}
        )
        if eff_occ_cat:
            mapped_profile["occupation.occupation_category"] = eff_occ_cat

        schemes, _ = self.scheme_repo.list_schemes(
            category=category,
            state=eff_state,
            limit=100,
        )
        rule_repo = EligibilityRuleRepository(db)

        occ_matched: list[EligibleSchemeItemResponse] = []
        general_matched: list[EligibleSchemeItemResponse] = []

        for scheme in schemes:
            rules = rule_repo.list_by_scheme(scheme.id)
            ok, match_kind, reason = self._evaluate_scheme_for_occupation(
                scheme=scheme,
                rules=rules,
                occ_cat=eff_occ_cat,
                occ_text=eff_occ_text,
                mapped_profile=mapped_profile,
                has_profile=bool(structured_profile),
            )
            if not ok:
                continue

            item = EligibleSchemeItemResponse.model_validate(scheme).model_copy(
                update={
                    "eligibility_match": match_kind,
                    "match_reason": reason,
                }
            )
            if match_kind == "occupation_match":
                occ_matched.append(item)
            else:
                general_matched.append(item)

        combined = occ_matched + general_matched
        return EligibleSchemesResponse(
            occupation_category=eff_occ_cat or None,
            occupation=eff_occ_text or None,
            has_profile=bool(structured_profile),
            items=combined,
            total=len(combined),
        )

    def get_scheme_details(self, scheme_id: UUID) -> SchemeDetailResponse:
        scheme = self.scheme_repo.get_by_id(scheme_id)
        if not scheme or not scheme.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Government scheme not found.",
            )
        return SchemeDetailResponse.model_validate(scheme)
