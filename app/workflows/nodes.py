
from datetime import datetime, timezone
from uuid import uuid4

from app.workflows.state import (
    RecruitmentWorkflowState,
)

from app.tools.recruitment_tools import (
    get_requisition_details,
    get_candidate_pipeline,
    get_requisition_bottlenecks,
)


def current_timestamp() -> str:

    return datetime.now(timezone.utc).isoformat()


def audit_event(
    stage: str,
    message: str,
) -> dict:

    return {
        "stage": stage,
        "message": message,
        "timestamp": current_timestamp(),
    }


def initialize_workflow(
    state: RecruitmentWorkflowState,
) -> dict:

    return {
        "workflow_id": (
            state.get("workflow_id")
            or str(uuid4())
        ),
        "started_at": current_timestamp(),
        "workflow_status": "RUNNING",
        "current_stage": "INITIALIZATION",
        "approval_required": False,
        "approval_status": "NOT_REQUIRED",
        "errors": [],
        "warnings": [],
        "audit_trail": [
            audit_event(
                "INITIALIZATION",
                "Recruitment workflow initialized.",
            )
        ],
    }


def load_requisition(
    state: RecruitmentWorkflowState,
) -> dict:

    try:

        details = get_requisition_details(
            client_id=state["client_id"],
            requisition_code=state["requisition_code"],
        )

        pipeline = get_candidate_pipeline(
            client_id=state["client_id"],
            requisition_code=state["requisition_code"],
        )

        return {
            "requisition_details": details,
            "candidate_pipeline": pipeline,
            "current_stage": "REQUISITION_LOADED",
            "audit_trail": state["audit_trail"] + [
                audit_event(
                    "REQUISITION_LOADED",
                    "Requisition and pipeline loaded.",
                )
            ],
        }

    except Exception as error:

        return {
            "workflow_status": "FAILED",
            "current_stage": "REQUISITION_LOAD_FAILED",
            "errors": state["errors"] + [
                {
                    "stage": "LOAD_REQUISITION",
                    "error_type": type(error).__name__,
                    "message": (
                        "Unable to load requisition data."
                    ),
                }
            ],
        }


def detect_bottlenecks(
    state: RecruitmentWorkflowState,
) -> dict:

    try:

        result = get_requisition_bottlenecks(
            client_id=state["client_id"],
            requisition_code=state["requisition_code"],
        )

        return {
            "bottlenecks": result["bottlenecks"],
            "bottleneck_count": result["bottleneck_count"],
            "current_stage": "BOTTLENECKS_DETECTED",
            "audit_trail": state["audit_trail"] + [
                audit_event(
                    "BOTTLENECKS_DETECTED",
                    (
                        f"{result['bottleneck_count']} "
                        "bottlenecks detected."
                    ),
                )
            ],
        }

    except Exception as error:

        return {
            "workflow_status": "FAILED",
            "current_stage": "BOTTLENECK_DETECTION_FAILED",
            "errors": state["errors"] + [
                {
                    "stage": "DETECT_BOTTLENECKS",
                    "error_type": type(error).__name__,
                    "message": (
                        "Unable to evaluate bottlenecks."
                    ),
                }
            ],
        }


def prepare_investigation(
    state: RecruitmentWorkflowState,
) -> dict:

    return {
        "workflow_status": "INVESTIGATION_REQUIRED",
        "current_stage": "INVESTIGATION_PREPARED",
        "audit_trail": state["audit_trail"] + [
            audit_event(
                "INVESTIGATION_PREPARED",
                "Bottlenecks require further investigation.",
            )
        ],
    }


def no_action_required(
    state: RecruitmentWorkflowState,
) -> dict:

    return {
        "workflow_status": "NO_ACTION_REQUIRED",
        "current_stage": "MONITORING_COMPLETED",
        "audit_trail": state["audit_trail"] + [
            audit_event(
                "MONITORING_COMPLETED",
                "No active bottlenecks detected.",
            )
        ],
    }


def finalize_workflow(
    state: RecruitmentWorkflowState,
) -> dict:

    return {
        "completed_at": current_timestamp(),
        "audit_trail": state["audit_trail"] + [
            audit_event(
                "WORKFLOW_FINALIZED",
                (
                    "Foundation workflow ended with status: "
                    f"{state['workflow_status']}"
                ),
            )
        ],
    }
