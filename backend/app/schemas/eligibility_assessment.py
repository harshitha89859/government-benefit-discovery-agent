from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.eligibility_rule import EligibilityRuleResponse


class ConditionEvaluationResult(str, Enum):
    SATISFIED = "SATISFIED"
    NOT_SATISFIED = "NOT_SATISFIED"
    UNKNOWN = "UNKNOWN"
    NEEDS_MANUAL_REVIEW = "NEEDS_MANUAL_REVIEW"


class OverallEligibilityResult(str, Enum):
    POTENTIALLY_ELIGIBLE = "POTENTIALLY_ELIGIBLE"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    NEEDS_MORE_INFORMATION = "NEEDS_MORE_INFORMATION"
    NEEDS_MANUAL_REVIEW = "NEEDS_MANUAL_REVIEW"


class AssessmentDetailOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    criterion_id: UUID | None
    criterion_name: str
    criterion_category: str
    profile_field: str
    actual_value: Any
    expected_value: Any
    operator: str
    is_mandatory: bool
    evaluation_result: str
    explanation: str
    source_url: str | None


class MissingInfoItem(BaseModel):
    profile_field: str
    criterion_name: str
    prompt: str


class AssessmentResponse(BaseModel):
    id: UUID
    scheme_id: UUID
    scheme_name: str
    department: str
    official_url: str
    overall_result: str
    evaluated_at: datetime
    rule_version: int
    simple_explanation: str
    details: list[AssessmentDetailOutput]
    satisfied_conditions: list[str]
    unsatisfied_conditions: list[str]
    missing_information: list[MissingInfoItem]
    manual_review_conditions: list[str]
    recommendations: list[str]
    official_source_urls: list[str]
    rules_last_verified_at: datetime | None
    agent_stages: list[dict[str, Any]]
    disclaimer: str
    created_at: datetime


class AssessmentHistoryItem(BaseModel):
    id: UUID
    scheme_id: UUID
    scheme_name: str
    overall_result: str
    evaluated_at: datetime
    rule_version: int
    satisfied_count: int
    unsatisfied_count: int
    missing_count: int
    manual_review_count: int


class SchemeRequirementsResponse(BaseModel):
    scheme_id: UUID
    scheme_name: str
    description: str
    department: str
    category: str
    applicable_state: str | None
    eligibility_summary: str
    official_url: str
    last_verified_at: datetime | None
    rule_version: int
    rules: list[EligibilityRuleResponse] = Field(default_factory=list)
