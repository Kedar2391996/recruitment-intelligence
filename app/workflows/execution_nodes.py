
from app.services.corrective_action_execution_service import (
    CorrectiveActionExecutionService,
)

from app.workflows.state import RecruitmentWorkflowState

from app.workflows.nodes import (
    audit_event,
    current_timestamp,
)


PENDING_EXECUTION_STATUSES = {
    "EXECUTION_RETRY_PENDING",
    "EXECUTION_IN_PROGRESS",
}


# --------------------------------------------------
# Execute human-approved corrective actions
# --------------------------------------------------

def execute_approved_actions(
    state: RecruitmentWorkflowState,
) -> dict:

    approved_ids = state.get(
        "approved_recommendation_ids",
        [],
    )

    if (
        state.get("approval_status")
        not in {"APPROVED", "PARTIALLY_APPROVED"}
        or not approved_ids
    ):

        return {
            "workflow_status": "EXECUTION_FAILED",
            "current_stage": "EXECUTION_FAILED",
            "execution_result": {
                "approved_action_count": 0,
                "executions": [],
                "errors": [
                    {
                        "code": "NO_APPROVED_ACTIONS",
                        "message": (
                            "No authorized corrective "
                            "actions are available."
                        ),
                    }
                ],
            },
            "audit_trail": [
                *state.get("audit_trail", []),
                audit_event(
                    "EXECUTION_FAILED",
                    "No approved corrective actions.",
                ),
            ],
        }

    try:

        service = CorrectiveActionExecutionService()

        result = service.execute_approved_actions(
            dict(state)
        )

        return {
            "execution_result": result,
            "workflow_status": "EXECUTION_IN_PROGRESS",
            "current_stage": "EXECUTION_PROCESSED",
            "completed_at": None,
            "audit_trail": [
                *state.get("audit_trail", []),
                audit_event(
                    "EXECUTION_PROCESSED",
                    (
                        "Processed approved corrective "
                        "actions. "
                        f"Succeeded: "
                        f"{result['succeeded_count']}; "
                        f"failed: "
                        f"{result['failed_count']}; "
                        f"blocked: "
                        f"{result['blocked_count']}; "
                        f"retry pending: "
                        f"{result['retry_pending_count']}."
                    ),
                ),
            ],
        }

    except Exception as exc:

        error = {
            "stage": "CORRECTIVE_ACTION_EXECUTION",
            "code": "EXECUTION_PROCESSING_ERROR",
            "message": (
                "Corrective action execution encountered "
                f"{type(exc).__name__}."
            ),
        }

        return {
            "workflow_status": (
                "EXECUTION_REVIEW_REQUIRED"
            ),
            "current_stage": "EXECUTION_ERROR",
            "execution_result": {
                "approved_action_count": len(approved_ids),
                "executions": [],
                "errors": [error],
            },
            "errors": [
                *state.get("errors", []),
                error,
            ],
            "audit_trail": [
                *state.get("audit_trail", []),
                audit_event(
                    "EXECUTION_ERROR",
                    error["message"],
                ),
            ],
        }


# --------------------------------------------------
# Determine overall workflow execution status
# --------------------------------------------------

def determine_execution_status(
    result: dict,
) -> str:

    approved_count = result.get(
        "approved_action_count",
        0,
    )

    succeeded_count = result.get(
        "succeeded_count",
        0,
    )

    failed_count = result.get(
        "failed_count",
        0,
    )

    blocked_count = result.get(
        "blocked_count",
        0,
    )

    retry_pending_count = result.get(
        "retry_pending_count",
        0,
    )

    in_progress_count = result.get(
        "in_progress_count",
        0,
    )

    outcome_unknown_count = result.get(
        "outcome_unknown_count",
        0,
    )

    errors = result.get("errors", [])

    if approved_count == 0:
        return "EXECUTION_FAILED"

    if errors or outcome_unknown_count > 0:
        return "EXECUTION_REVIEW_REQUIRED"

    accounted_count = (
        succeeded_count
        + failed_count
        + blocked_count
        + retry_pending_count
        + in_progress_count
        + outcome_unknown_count
    )

    if accounted_count != approved_count:
        return "EXECUTION_REVIEW_REQUIRED"

    if in_progress_count > 0:
        return "EXECUTION_IN_PROGRESS"

    if retry_pending_count > 0:
        return "EXECUTION_RETRY_PENDING"

    if succeeded_count == approved_count:
        return "COMPLETED"

    if succeeded_count > 0:
        return "PARTIALLY_COMPLETED"

    return "EXECUTION_FAILED"


# --------------------------------------------------
# Evaluate execution results
# --------------------------------------------------

def evaluate_execution_results(
    state: RecruitmentWorkflowState,
) -> dict:

    result = state.get("execution_result") or {}

    workflow_status = determine_execution_status(
        result
    )

    execution_by_recommendation = {
        item["recommendation_id"]: item
        for item in result.get("executions", [])
    }

    # Keep the original approved recommendation
    # snapshots unchanged.
    #
    # Execution results are stored separately.
    # This preserves registration idempotency and
    # approval integrity during workflow recovery.

    recommendation_execution_statuses = {}

    for recommendation in state.get(
        "recommendations",
        [],
    ):

        recommendation_id = recommendation[
            "recommendation_id"
        ]

        execution = execution_by_recommendation.get(
            recommendation_id
        )

        if execution:

            recommendation_execution_statuses[
                recommendation_id
            ] = {
                "execution_id": execution["execution_id"],
                "execution_status": (
                    execution["execution_status"]
                ),
                "attempt_count": execution["attempt_count"],
                "execution_result": execution.get(
                    "execution_result"
                ),
                "last_error_code": execution.get(
                    "last_error_code"
                ),
                "last_error_message": execution.get(
                    "last_error_message"
                ),
                "next_retry_at": execution.get(
                    "next_retry_at"
                ),
            }

        else:

            recommendation_execution_statuses[
                recommendation_id
            ] = {
                "execution_id": None,
                "execution_status": recommendation.get(
                    "execution_status",
                    "NOT_STARTED",
                ),
            }

    enriched_result = {
        **result,
        "workflow_execution_status": workflow_status,
        "recommendation_execution_statuses": (
            recommendation_execution_statuses
        ),
        "evaluated_at": current_timestamp(),
    }

    return {
        "workflow_status": workflow_status,
        "current_stage": "EXECUTION_EVALUATED",
        "execution_result": enriched_result,
        "completed_at": None,
        "audit_trail": [
            *state.get("audit_trail", []),
            audit_event(
                "EXECUTION_EVALUATED",
                (
                    "Corrective action execution outcome: "
                    f"{workflow_status}."
                ),
            ),
        ],
    }


# --------------------------------------------------
# Finalize execution workflow
# --------------------------------------------------

def finalize_execution_workflow(
    state: RecruitmentWorkflowState,
) -> dict:

    workflow_status = state.get(
        "workflow_status",
        "EXECUTION_REVIEW_REQUIRED",
    )

    if workflow_status in PENDING_EXECUTION_STATUSES:

        return {
            "current_stage": "EXECUTION_PENDING",
            "completed_at": None,
            "audit_trail": [
                *state.get("audit_trail", []),
                audit_event(
                    "EXECUTION_PENDING",
                    (
                        "Workflow requires subsequent "
                        "execution processing."
                    ),
                ),
            ],
        }

    if workflow_status == "EXECUTION_REVIEW_REQUIRED":

        return {
            "current_stage": "EXECUTION_REVIEW_REQUIRED",
            "completed_at": None,
            "audit_trail": [
                *state.get("audit_trail", []),
                audit_event(
                    "EXECUTION_REVIEW_REQUIRED",
                    (
                        "Execution requires investigation "
                        "before final completion."
                    ),
                ),
            ],
        }

    return {
        "current_stage": "WORKFLOW_FINALIZED",
        "completed_at": current_timestamp(),
        "audit_trail": [
            *state.get("audit_trail", []),
            audit_event(
                "WORKFLOW_FINALIZED",
                (
                    "Recruitment intelligence workflow "
                    f"finished with status {workflow_status}."
                ),
            ),
        ],
    }
