from typing import Any, TypedDict


class EligibilityAgentState(TypedDict, total=False):
    """LangGraph state shared across the 8-stage Eligibility Analysis workflow."""

    user_id: str
    scheme_id: str

    # Node 1
    has_citizen_profile: bool
    structured_profile: Any
    profile_missing_fields: list[str]

    # Node 2
    scheme_data: dict[str, Any]
    rules: list[dict[str, Any]]
    official_source_urls: list[str]
    rules_last_verified_at: str | None

    # Node 3
    mapped_profile: dict[str, Any]

    # Node 4
    rule_evaluations: list[dict[str, Any]]
    rule_version: int

    # Node 5 & 6
    overall_result: str
    satisfied_conditions: list[str]
    unsatisfied_conditions: list[str]
    missing_information: list[dict[str, str]]
    manual_review_conditions: list[str]

    # Node 7
    simple_explanation: str
    recommendations: list[str]

    # Node 8
    validation_passed: bool
    agent_stages: list[dict[str, Any]]
