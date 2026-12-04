
from langgraph.types import interrupt

from app.tools.workforce_tools import (
    get_authorized_approvers,
)

from app.workflows.approval_schemas import (
    ApprovalSubmission,
    ApprovalDecision,
)

from app.workflows.state import (
    RecruitmentWorkflowState,
)

from app.workflows.nodes import (
    audit_event,
    current_timestamp,
)


def get_pending_recommendations(
    state: RecruitmentWorkflowState,
) -> list[dict]:

    return [
        item
        for item in state.get("recommendations", [])
        if (
            item.get("execution_mode") == "AUTOMATED"
            and item.get("approval_required") is True
            and item.get("approval_status") == "PENDING"
            and item.get("validation_status") == "VALIDATED"
            and item.get("execution_status") == "NOT_STARTED"
        )
    ]


def validate_approval_submission(
    state: RecruitmentWorkflowState,
    actor_user_id: int,
    submission: ApprovalSubmission,
) -> None:

    if state.get("workflow_status") != "AWAITING_APPROVAL":

        raise ValueError(
            "Workflow is not awaiting approval."
        )

    if state.get("approval_status") != "PENDING":

        raise ValueError(
            "Workflow approval has already been processed."
        )

    if (
        type(actor_user_id) is not int
        or actor_user_id <= 0
    ):

        raise ValueError(
            "Invalid approval actor."
        )

    # Retrieve current authorization from the database.

    approver_response = get_authorized_approvers(
        client_id=state["client_id"]
    )

    # Validate response scope.

    if approver_response.get("client_id") != state["client_id"]:

        raise PermissionError(
            "Approver response client scope mismatch."
        )

    # Extract the actual list of authorized managers.

    approvers = approver_response[
        "authorized_approvers"
    ]

    authorized_user_ids = {
        item["user_id"]
        for item in approvers
    }

    if actor_user_id not in authorized_user_ids:

        raise PermissionError(
            "User is not authorized to approve "
            "recommendations for this client."
        )

    pending = get_pending_recommendations(
        state
    )

    expected_ids = {
        item["recommendation_id"]
        for item in pending
    }

    submitted_ids = {
        item.recommendation_id
        for item in submission.decisions
    }

    if not expected_ids:

        raise ValueError(
            "No pending automated recommendations found."
        )

    if submitted_ids != expected_ids:

        raise ValueError(
            "Submit exactly one decision for every "
            "pending automated recommendation."
        )


def await_human_approval(
    state: RecruitmentWorkflowState,
) -> dict:

    pending = get_pending_recommendations(
        state
    )

    if not pending:

        return {
            "workflow_status": "FAILED",
            "current_stage": "APPROVAL_FAILED",
            "errors": [
                *state.get("errors", []),
                {
                    "stage": "HUMAN_APPROVAL",
                    "code": "NO_PENDING_RECOMMENDATIONS",
                    "message": (
                        "No pending automated "
                        "recommendations found."
                    ),
                },
            ],
        }

    # Pause workflow and persist state.

    resume_data = interrupt({
        "interrupt_type": "HUMAN_APPROVAL",

        "workflow_id": state["workflow_id"],

        "client_id": state["client_id"],

        "requisition_code": state[
            "requisition_code"
        ],

        "message": (
            "Authorized MSP Operations Manager "
            "approval is required."
        ),

        "recommendations": pending,
    })

    # Resume and validate the manager's decisions.

    try:

        actor_user_id = resume_data[
            "actor_user_id"
        ]

        submission = ApprovalSubmission.model_validate(
            resume_data["submission"]
        )

        validate_approval_submission(
            state=state,
            actor_user_id=actor_user_id,
            submission=submission,
        )

    except Exception as error:

        return {
            "workflow_status": "FAILED",
            "current_stage": "APPROVAL_FAILED",
            "errors": [
                *state.get("errors", []),
                {
                    "stage": "HUMAN_APPROVAL",
                    "code": "INVALID_APPROVAL",
                    "message": (
                        "Approval validation failed: "
                        f"{type(error).__name__}"
                    ),
                },
            ],
        }

    decided_at = current_timestamp()

    decision_map = {
        item.recommendation_id: item
        for item in submission.decisions
    }

    approved_ids = []
    rejected_ids = []
    updated_recommendations = []
    approval_records = []

    for recommendation in state.get(
        "recommendations", []
    ):

        updated = dict(recommendation)

        recommendation_id = updated[
            "recommendation_id"
        ]

        decision = decision_map.get(
            recommendation_id
        )

        # Preserve manual recommendations.

        if decision is None:

            updated_recommendations.append(
                updated
            )

            continue

        updated["approval_status"] = (
            decision.decision.value
        )

        updated["approval_decided_by"] = (
            actor_user_id
        )

        updated["approval_decided_at"] = (
            decided_at
        )

        updated["approval_comments"] = (
            decision.comments
        )

        if decision.decision == ApprovalDecision.APPROVED:

            approved_ids.append(
                recommendation_id
            )

            updated["execution_status"] = (
                "NOT_STARTED"
            )

        else:

            rejected_ids.append(
                recommendation_id
            )

            updated["execution_status"] = (
                "NOT_AUTHORIZED"
            )

        approval_records.append({
            "recommendation_id": recommendation_id,
            "decision": decision.decision.value,
            "decided_by": actor_user_id,
            "decided_at": decided_at,
            "comments": decision.comments,
        })

        updated_recommendations.append(
            updated
        )

    if approved_ids and rejected_ids:

        approval_status = "PARTIALLY_APPROVED"

    elif approved_ids:

        approval_status = "APPROVED"

    else:

        approval_status = "REJECTED"

    workflow_status = (
        "READY_FOR_EXECUTION"
        if approved_ids
        else "REJECTED"
    )

    return {
        "recommendations": updated_recommendations,

        "approval_status": approval_status,

        "approved_by": (
            actor_user_id
            if approved_ids
            else None
        ),

        "approval_decided_at": decided_at,

        "approval_decisions": approval_records,

        "approved_recommendation_ids": approved_ids,

        "rejected_recommendation_ids": rejected_ids,

        "workflow_status": workflow_status,

        "current_stage": "HUMAN_APPROVAL_COMPLETED",

        "audit_trail": [
            *state.get("audit_trail", []),

            audit_event(
                "HUMAN_APPROVAL",
                (
                    f"User {actor_user_id} submitted "
                    f"{len(approved_ids)} approval(s) "
                    f"and {len(rejected_ids)} rejection(s)."
                ),
            ),
        ],
    }
