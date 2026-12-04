
from typing import TypedDict, Any, Literal


class RecruitmentWorkflowState(
    TypedDict,
    total=False,
):

    # Workflow identity

    workflow_id: str
    client_id: int
    requisition_code: str

    trigger_type: Literal[
        "MANUAL",
        "SCHEDULED",
        "EVENT_DRIVEN",
    ]

    started_at: str

    # Authoritative recruitment evidence

    requisition_details: dict[str, Any]
    candidate_pipeline: dict[str, Any]

    bottlenecks: list[dict[str, Any]]
    bottleneck_count: int

    # Specialized agent outputs

    root_cause_analysis: dict[str, Any]
    supplier_intelligence: dict[str, Any]
    policy_intelligence: dict[str, Any]

    recommendation_analysis: dict[str, Any]

    agent_statuses: dict[str, str]

    # Recommendation validation

    recommendations: list[dict[str, Any]]
    validation_result: dict[str, Any]

    # Human approval

    approval_required: bool

    approval_status: Literal[
        "NOT_REQUIRED",
        "PENDING",
        "APPROVED",
        "REJECTED",
        "PARTIALLY_APPROVED",
    ]

    authorized_approvers: list[dict[str, Any]]

    approved_by: int | None
    approval_comments: str | None

    approval_decisions: list[dict[str, Any]]

    approval_decided_at: str | None

    approved_recommendation_ids: list[str]
    rejected_recommendation_ids: list[str]

    # Execution

    execution_result: dict[str, Any]

    # Workflow lifecycle

    workflow_status: str
    current_stage: str
    completed_at: str | None

    # Observability

    errors: list[dict[str, Any]]
    warnings: list[str]
    audit_trail: list[dict[str, Any]]
