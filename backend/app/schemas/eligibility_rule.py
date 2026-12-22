from datetime import datetime
from enum import Enum
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RuleOperator(str, Enum):
    EQUALS = "EQUALS"
    NOT_EQUALS = "NOT_EQUALS"
    GREATER_THAN = "GREATER_THAN"
    GREATER_THAN_OR_EQUAL = "GREATER_THAN_OR_EQUAL"
    LESS_THAN = "LESS_THAN"
    LESS_THAN_OR_EQUAL = "LESS_THAN_OR_EQUAL"
    IN = "IN"
    NOT_IN = "NOT_IN"
    BETWEEN = "BETWEEN"
    EXISTS = "EXISTS"
    NOT_EXISTS = "NOT_EXISTS"


class LogicalOperator(str, Enum):
    AND = "AND"
    OR = "OR"


class RuleVerificationStatus(str, Enum):
    VERIFIED = "verified"
    NEEDS_REVIEW = "needs_review"
    AMBIGUOUS = "ambiguous"
    OUTDATED = "outdated"


class CriterionCategory(str, Enum):
    AGE = "age"
    INCOME = "income"
    LOCATION = "location"
    EDUCATION = "education"
    OCCUPATION = "occupation"
    EMPLOYMENT = "employment"
    RESIDENCY = "residency"
    FAMILY = "family"
    SCHEME_SPECIFIC = "scheme_specific"


NUMERIC_OPERATORS = {
    RuleOperator.GREATER_THAN,
    RuleOperator.GREATER_THAN_OR_EQUAL,
    RuleOperator.LESS_THAN,
    RuleOperator.LESS_THAN_OR_EQUAL,
}
LIST_OPERATORS = {RuleOperator.IN, RuleOperator.NOT_IN}


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_operator_expected_value(
    operator: RuleOperator,
    expected_value: Any,
) -> None:
    if operator in NUMERIC_OPERATORS and not _is_number(expected_value):
        raise ValueError(f"Operator {operator.value} requires a numeric expected_value.")
    if operator in LIST_OPERATORS:
        if not isinstance(expected_value, list) or len(expected_value) == 0:
            raise ValueError(f"Operator {operator.value} requires a non-empty list expected_value.")
    if operator == RuleOperator.BETWEEN:
        if (
            not isinstance(expected_value, list)
            or len(expected_value) != 2
            or not _is_number(expected_value[0])
            or not _is_number(expected_value[1])
            or expected_value[0] > expected_value[1]
        ):
            raise ValueError("Operator BETWEEN requires a 2-number [min, max] list with min <= max.")


def validate_http_url(url: str) -> str:
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("official_source_url must be a valid http/https URL.")
    return cleaned


class EligibilityRuleCreateRequest(BaseModel):
    scheme_id: UUID
    criterion_name: str = Field(..., min_length=2, max_length=200)
    criterion_description: str | None = Field(default=None, max_length=1000)
    criterion_category: CriterionCategory
    profile_field: str = Field(..., min_length=2, max_length=120)
    operator: RuleOperator
    expected_value: Any = None
    is_mandatory: bool = True
    condition_group: str = Field(default="default", min_length=1, max_length=64)
    logical_operator: LogicalOperator = LogicalOperator.AND
    official_source_url: str = Field(..., min_length=8, max_length=1000)
    verification_status: RuleVerificationStatus = RuleVerificationStatus.VERIFIED
    last_verified_at: datetime | None = None

    @field_validator("official_source_url")
    @classmethod
    def check_url(cls, value: str) -> str:
        return validate_http_url(value)

    @model_validator(mode="after")
    def check_operator_payload(self) -> "EligibilityRuleCreateRequest":
        validate_operator_expected_value(self.operator, self.expected_value)
        return self


class EligibilityRuleUpdateRequest(BaseModel):
    criterion_name: str | None = Field(default=None, min_length=2, max_length=200)
    criterion_description: str | None = Field(default=None, max_length=1000)
    criterion_category: CriterionCategory | None = None
    profile_field: str | None = Field(default=None, min_length=2, max_length=120)
    operator: RuleOperator | None = None
    expected_value: Any = None
    is_mandatory: bool | None = None
    condition_group: str | None = Field(default=None, min_length=1, max_length=64)
    logical_operator: LogicalOperator | None = None
    official_source_url: str | None = Field(default=None, min_length=8, max_length=1000)
    verification_status: RuleVerificationStatus | None = None
    last_verified_at: datetime | None = None

    @field_validator("official_source_url")
    @classmethod
    def check_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_http_url(value)


class EligibilityRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scheme_id: UUID
    criterion_name: str
    criterion_description: str | None
    criterion_category: str
    profile_field: str
    operator: str
    expected_value: Any
    is_mandatory: bool
    condition_group: str
    logical_operator: str
    official_source_url: str
    verification_status: str
    last_verified_at: datetime | None
    rule_version: int
    created_at: datetime
    updated_at: datetime
