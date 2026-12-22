import logging
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.agents.eligibility.graph import run_eligibility_workflow
from app.agents.eligibility.state import EligibilityAgentState
from app.agents.llm_client import LLMService
from app.models.eligibility_assessment import EligibilityAssessment
from app.models.eligibility_assessment_detail import EligibilityAssessmentDetail
from app.models.eligibility_rule import SchemeEligibilityRule
from app.models.user import User
from app.repositories.eligibility_assessment_repository import EligibilityAssessmentRepository
from app.repositories.eligibility_rule_repository import EligibilityRuleRepository
from app.repositories.scheme_repository import SchemeRepository
from app.schemas.eligibility_assessment import (
    AssessmentDetailOutput,
    AssessmentHistoryItem,
    AssessmentResponse,
    ConditionEvaluationResult,
    MissingInfoItem,
    SchemeRequirementsResponse,
)
from app.schemas.eligibility_rule import (
    EligibilityRuleCreateRequest,
    EligibilityRuleResponse,
    EligibilityRuleUpdateRequest,
    RuleOperator,
    validate_operator_expected_value,
)

logger = logging.getLogger(__name__)

ELIGIBILITY_DISCLAIMER = (
    "This preliminary eligibility analysis is based on stored official scheme criteria and your "
    "citizen profile. It does not constitute an official government eligibility decision or "
    "guarantee benefit approval."
)


class EligibilityService:
    """Orchestrates citizen eligibility assessments and admin eligibility rule management."""

    def __init__(
        self,
        db: Session,
        scheme_repo: SchemeRepository,
        rule_repo: EligibilityRuleRepository,
        assessment_repo: EligibilityAssessmentRepository,
        llm_service: LLMService | None = None,
    ) -> None:
        self.db = db
        self.scheme_repo = scheme_repo
        self.rule_repo = rule_repo
        self.assessment_repo = assessment_repo
        self.llm_service = llm_service or LLMService()

    def get_scheme_requirements(self, scheme_id: UUID) -> SchemeRequirementsResponse:
        scheme = self.scheme_repo.get_by_id(scheme_id)
        if not scheme or not scheme.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Government scheme not found.",
            )
        rules = self.rule_repo.list_by_scheme(scheme_id)
        max_ver = max((r.rule_version for r in rules), default=1)
        return SchemeRequirementsResponse(
            scheme_id=scheme.id,
            scheme_name=scheme.scheme_name,
            description=scheme.description,
            department=scheme.department,
            category=scheme.category,
            applicable_state=scheme.applicable_state,
            eligibility_summary=scheme.eligibility_summary,
            official_url=scheme.official_url,
            last_verified_at=scheme.last_verified_at,
            rule_version=max_ver,
            rules=[EligibilityRuleResponse.model_validate(r) for r in rules],
        )

    def analyze_eligibility(
        self,
        *,
        user: User,
        scheme_id: UUID,
    ) -> AssessmentResponse:
        scheme = self.scheme_repo.get_by_id(scheme_id)
        if not scheme or not scheme.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Government scheme not found.",
            )

        initial_state: EligibilityAgentState = {
            "user_id": str(user.id),
            "scheme_id": str(scheme_id),
            "agent_stages": [],
        }

        try:
            final_state = run_eligibility_workflow(
                db=self.db,
                initial_state=initial_state,
                llm_service=self.llm_service,
            )
        except HTTPException:
            raise
        except TimeoutError as exc:
            logger.warning("Eligibility analysis timed out for user_id=%s", user.id)
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Eligibility analysis timed out. Please try again.",
            ) from exc
        except Exception as exc:
            logger.exception("Eligibility workflow failed for user_id=%s", user.id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to complete eligibility analysis right now.",
            ) from exc

        now = datetime.now(timezone.utc)
        summary_payload = {
            "simple_explanation": final_state.get("simple_explanation", ""),
            "satisfied_conditions": final_state.get("satisfied_conditions") or [],
            "unsatisfied_conditions": final_state.get("unsatisfied_conditions") or [],
            "missing_information": final_state.get("missing_information") or [],
            "manual_review_conditions": final_state.get("manual_review_conditions") or [],
            "recommendations": final_state.get("recommendations") or [],
            "official_source_urls": final_state.get("official_source_urls") or [scheme.official_url],
            "rules_last_verified_at": final_state.get("rules_last_verified_at"),
            "agent_stages": final_state.get("agent_stages") or [],
            "disclaimer": ELIGIBILITY_DISCLAIMER,
        }

        assessment = EligibilityAssessment(
            user_id=user.id,
            scheme_id=scheme.id,
            overall_result=final_state.get("overall_result", "NEEDS_MANUAL_REVIEW"),
            evaluated_at=now,
            rule_version=int(final_state.get("rule_version") or 1),
            summary=summary_payload,
        )

        details: list[EligibilityAssessmentDetail] = []
        for ev in final_state.get("rule_evaluations") or []:
            crit_uuid = UUID(ev["criterion_id"]) if ev.get("criterion_id") else None
            details.append(
                EligibilityAssessmentDetail(
                    criterion_id=crit_uuid,
                    criterion_name=ev["criterion_name"],
                    criterion_category=ev["criterion_category"],
                    profile_field=ev["profile_field"],
                    actual_value=ev.get("actual_value"),
                    expected_value=ev.get("expected_value"),
                    operator=ev["operator"],
                    is_mandatory=bool(ev.get("is_mandatory", True)),
                    evaluation_result=ev["evaluation_result"],
                    explanation=ev["explanation"],
                    source_url=ev.get("source_url"),
                )
            )

        saved = self.assessment_repo.create_assessment(
            assessment=assessment,
            details=details,
        )
        return self._to_assessment_response(saved)

    def list_user_assessments(self, user: User) -> list[AssessmentHistoryItem]:
        records = self.assessment_repo.list_by_user(user.id)
        history: list[AssessmentHistoryItem] = []
        for rec in records:
            details = rec.details or []
            history.append(
                AssessmentHistoryItem(
                    id=rec.id,
                    scheme_id=rec.scheme_id,
                    scheme_name=rec.scheme.scheme_name if rec.scheme else "Scheme",
                    overall_result=rec.overall_result,
                    evaluated_at=rec.evaluated_at,
                    rule_version=rec.rule_version,
                    satisfied_count=sum(
                        1 for d in details if d.evaluation_result == ConditionEvaluationResult.SATISFIED.value
                    ),
                    unsatisfied_count=sum(
                        1 for d in details if d.evaluation_result == ConditionEvaluationResult.NOT_SATISFIED.value
                    ),
                    missing_count=sum(
                        1 for d in details if d.evaluation_result == ConditionEvaluationResult.UNKNOWN.value
                    ),
                    manual_review_count=sum(
                        1
                        for d in details
                        if d.evaluation_result == ConditionEvaluationResult.NEEDS_MANUAL_REVIEW.value
                    ),
                )
            )
        return history

    def get_assessment_for_user(
        self,
        *,
        user: User,
        assessment_id: UUID,
    ) -> AssessmentResponse:
        record = self.assessment_repo.get_by_id_and_user(assessment_id, user.id)
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Eligibility assessment not found.",
            )
        return self._to_assessment_response(record)

    def refresh_assessment(
        self,
        *,
        user: User,
        assessment_id: UUID,
    ) -> AssessmentResponse:
        existing = self.assessment_repo.get_by_id_and_user(assessment_id, user.id)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Eligibility assessment not found.",
            )
        return self.analyze_eligibility(user=user, scheme_id=existing.scheme_id)

    # ---- Administrator Rule Management ----

    def create_rule(self, payload: EligibilityRuleCreateRequest) -> EligibilityRuleResponse:
        scheme = self.scheme_repo.get_by_id(payload.scheme_id)
        if not scheme:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target scheme not found.",
            )
        rule = SchemeEligibilityRule(
            scheme_id=payload.scheme_id,
            criterion_name=payload.criterion_name,
            criterion_description=payload.criterion_description,
            criterion_category=payload.criterion_category.value,
            profile_field=payload.profile_field,
            operator=payload.operator.value,
            expected_value=payload.expected_value,
            is_mandatory=payload.is_mandatory,
            condition_group=payload.condition_group,
            logical_operator=payload.logical_operator.value,
            official_source_url=payload.official_source_url,
            verification_status=payload.verification_status.value,
            last_verified_at=payload.last_verified_at
            or (datetime.now(timezone.utc) if payload.verification_status.value == "verified" else None),
            rule_version=1,
        )
        saved = self.rule_repo.create(rule)
        return EligibilityRuleResponse.model_validate(saved)

    def list_rules_for_scheme(self, scheme_id: UUID) -> list[EligibilityRuleResponse]:
        rules = self.rule_repo.list_by_scheme(scheme_id)
        return [EligibilityRuleResponse.model_validate(r) for r in rules]

    def update_rule(
        self,
        rule_id: UUID,
        payload: EligibilityRuleUpdateRequest,
    ) -> EligibilityRuleResponse:
        rule = self.rule_repo.get_by_id(rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Eligibility rule not found.",
            )

        fields_set = payload.model_fields_set
        if "criterion_name" in fields_set and payload.criterion_name is not None:
            rule.criterion_name = payload.criterion_name
        if "criterion_description" in fields_set:
            rule.criterion_description = payload.criterion_description
        if "criterion_category" in fields_set and payload.criterion_category is not None:
            rule.criterion_category = payload.criterion_category.value
        if "profile_field" in fields_set and payload.profile_field is not None:
            rule.profile_field = payload.profile_field
        if "operator" in fields_set and payload.operator is not None:
            rule.operator = payload.operator.value
        if "expected_value" in fields_set:
            rule.expected_value = payload.expected_value
        if "is_mandatory" in fields_set and payload.is_mandatory is not None:
            rule.is_mandatory = payload.is_mandatory
        if "condition_group" in fields_set and payload.condition_group is not None:
            rule.condition_group = payload.condition_group
        if "logical_operator" in fields_set and payload.logical_operator is not None:
            rule.logical_operator = payload.logical_operator.value
        if "official_source_url" in fields_set and payload.official_source_url is not None:
            rule.official_source_url = payload.official_source_url
        if "verification_status" in fields_set and payload.verification_status is not None:
            rule.verification_status = payload.verification_status.value
        if "last_verified_at" in fields_set:
            rule.last_verified_at = payload.last_verified_at

        try:
            validate_operator_expected_value(RuleOperator(rule.operator), rule.expected_value)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        rule.rule_version = int(rule.rule_version or 1) + 1
        saved = self.rule_repo.save(rule)
        return EligibilityRuleResponse.model_validate(saved)

    def delete_rule(self, rule_id: UUID) -> None:
        rule = self.rule_repo.get_by_id(rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Eligibility rule not found.",
            )
        self.rule_repo.delete(rule)

    def verify_rule(self, rule_id: UUID) -> EligibilityRuleResponse:
        rule = self.rule_repo.get_by_id(rule_id)
        if not rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Eligibility rule not found.",
            )
        verified = self.rule_repo.mark_verified(rule)
        return EligibilityRuleResponse.model_validate(verified)

    @staticmethod
    def _to_assessment_response(record: EligibilityAssessment) -> AssessmentResponse:
        summary = record.summary or {}
        last_ver_raw = summary.get("rules_last_verified_at")
        last_ver_dt = None
        if isinstance(last_ver_raw, str) and last_ver_raw:
            try:
                last_ver_dt = datetime.fromisoformat(last_ver_raw.replace("Z", "+00:00"))
            except ValueError:
                last_ver_dt = None

        return AssessmentResponse(
            id=record.id,
            scheme_id=record.scheme_id,
            scheme_name=record.scheme.scheme_name if record.scheme else "Scheme",
            department=record.scheme.department if record.scheme else "",
            official_url=record.scheme.official_url if record.scheme else "",
            overall_result=record.overall_result,
            evaluated_at=record.evaluated_at,
            rule_version=record.rule_version,
            simple_explanation=summary.get("simple_explanation", ""),
            details=[AssessmentDetailOutput.model_validate(d) for d in (record.details or [])],
            satisfied_conditions=list(summary.get("satisfied_conditions") or []),
            unsatisfied_conditions=list(summary.get("unsatisfied_conditions") or []),
            missing_information=[
                MissingInfoItem.model_validate(m)
                for m in (summary.get("missing_information") or [])
            ],
            manual_review_conditions=list(summary.get("manual_review_conditions") or []),
            recommendations=list(summary.get("recommendations") or []),
            official_source_urls=list(summary.get("official_source_urls") or []),
            rules_last_verified_at=last_ver_dt,
            agent_stages=list(summary.get("agent_stages") or []),
            disclaimer=summary.get("disclaimer", ELIGIBILITY_DISCLAIMER),
            created_at=record.created_at,
        )
