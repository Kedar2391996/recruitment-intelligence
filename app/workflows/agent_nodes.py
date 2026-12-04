
from app.agents.root_cause_agent import (
    RootCauseAgent,
)

from app.agents.supplier_intelligence_agent import (
    SupplierIntelligenceAgent,
)

from app.agents.policy_intelligence_agent import (
    PolicyIntelligenceAgent,
)

from app.agents.recommendation_agent import (
    RecommendationAgent,
)

from app.tools.workforce_tools import (
    get_authorized_approvers,
)

from app.workflows.state import (
    RecruitmentWorkflowState,
)

from app.workflows.nodes import audit_event


def agent_success(
    state: RecruitmentWorkflowState,
    agent_name: str,
    output_key: str,
    result: dict,
) -> dict:

    return {
        output_key: result,

        "agent_statuses": {
            **state.get("agent_statuses", {}),
            agent_name: "COMPLETED",
        },

        "current_stage": (
            f"{agent_name}_COMPLETED"
        ),

        "audit_trail": [
            *state.get("audit_trail", []),
            audit_event(
                agent_name,
                f"{agent_name} completed successfully.",
            ),
        ],
    }


def agent_failure(
    state: RecruitmentWorkflowState,
    agent_name: str,
    result: dict,
    output_key: str | None = None,
) -> dict:

    error = result.get("error") or {}

    update = {
        "workflow_status": "FAILED",

        "current_stage": (
            f"{agent_name}_FAILED"
        ),

        "agent_statuses": {
            **state.get("agent_statuses", {}),
            agent_name: "FAILED",
        },

        "errors": [
            *state.get("errors", []),
            {
                "stage": agent_name,
                "code": error.get(
                    "code",
                    "AGENT_FAILED",
                ),
                "message": error.get(
                    "message",
                    "Agent processing failed.",
                ),
                "attempts": result.get(
                    "attempts", []
                ),
            },
        ],

        "audit_trail": [
            *state.get("audit_trail", []),
            audit_event(
                agent_name,
                f"{agent_name} failed.",
            ),
        ],
    }

    if output_key:

        update[output_key] = result

    return update


def unexpected_failure(
    state: RecruitmentWorkflowState,
    agent_name: str,
    error: Exception,
) -> dict:

    return agent_failure(
        state=state,
        agent_name=agent_name,
        result={
            "success": False,
            "error": {
                "code": "UNEXPECTED_AGENT_ERROR",
                "message": (
                    f"Unexpected error: "
                    f"{type(error).__name__}"
                ),
            },
        },
    )


def run_root_cause_agent(
    state: RecruitmentWorkflowState,
) -> dict:

    agent_name = "ROOT_CAUSE"

    try:

        result = RootCauseAgent().analyze(
            requisition_details=state[
                "requisition_details"
            ],
            candidate_pipeline=state[
                "candidate_pipeline"
            ],
            bottlenecks=state["bottlenecks"],
        )

        if not result["success"]:

            return agent_failure(
                state,
                agent_name,
                result,
                "root_cause_analysis",
            )

        return agent_success(
            state,
            agent_name,
            "root_cause_analysis",
            result,
        )

    except Exception as error:

        return unexpected_failure(
            state,
            agent_name,
            error,
        )


def run_supplier_intelligence_agent(
    state: RecruitmentWorkflowState,
) -> dict:

    agent_name = "SUPPLIER_INTELLIGENCE"

    supplier_related = any(
        "SUPPLIER" in item["bottleneck_type"]
        or "CANDIDATE_SUBMISSION"
        in item["bottleneck_type"]
        or "INSUFFICIENT"
        in item["bottleneck_type"]
        or "BROADCAST"
        in item["bottleneck_type"]
        for item in state["bottlenecks"]
    )

    if not supplier_related:

        return {
            "supplier_intelligence": {
                "success": True,
                "status": "NOT_REQUIRED",
                "potential_supplier_ids": [],
            },

            "agent_statuses": {
                **state.get(
                    "agent_statuses", {}
                ),
                agent_name: "SKIPPED",
            },

            "current_stage": (
                "SUPPLIER_INTELLIGENCE_SKIPPED"
            ),

            "audit_trail": [
                *state.get("audit_trail", []),
                audit_event(
                    agent_name,
                    "Supplier investigation "
                    "is not required.",
                ),
            ],
        }

    try:

        result = (
            SupplierIntelligenceAgent().analyze(
                client_id=state["client_id"],
                requisition_details=state[
                    "requisition_details"
                ],
                candidate_pipeline=state[
                    "candidate_pipeline"
                ],
                bottlenecks=state["bottlenecks"],
                root_cause_analysis=state[
                    "root_cause_analysis"
                ]["analysis"],
            )
        )

        if not result["success"]:

            return agent_failure(
                state,
                agent_name,
                result,
                "supplier_intelligence",
            )

        return agent_success(
            state,
            agent_name,
            "supplier_intelligence",
            result,
        )

    except Exception as error:

        return unexpected_failure(
            state,
            agent_name,
            error,
        )


def run_policy_intelligence_agent(
    state: RecruitmentWorkflowState,
) -> dict:

    agent_name = "POLICY_INTELLIGENCE"

    try:

        result = (
            PolicyIntelligenceAgent().analyze(
                client_id=state["client_id"],
                requisition_details=state[
                    "requisition_details"
                ],
                bottlenecks=state["bottlenecks"],
                root_cause_analysis=state[
                    "root_cause_analysis"
                ]["analysis"],
                supplier_intelligence=state[
                    "supplier_intelligence"
                ],
            )
        )

        if not result["success"]:

            return agent_failure(
                state,
                agent_name,
                result,
                "policy_intelligence",
            )

        update = agent_success(
            state,
            agent_name,
            "policy_intelligence",
            result,
        )

        policy_warnings = result.get(
            "evidence", {}
        ).get("warnings", [])

        if policy_warnings:

            update["warnings"] = [
                *state.get("warnings", []),
                *[
                    str(warning)
                    for warning in policy_warnings
                ],
            ]

        return update

    except Exception as error:

        return unexpected_failure(
            state,
            agent_name,
            error,
        )


def run_recommendation_agent(
    state: RecruitmentWorkflowState,
) -> dict:

    agent_name = "RECOMMENDATION"

    try:

        result = RecommendationAgent().recommend(
            requisition_details=state[
                "requisition_details"
            ],
            candidate_pipeline=state[
                "candidate_pipeline"
            ],
            bottlenecks=state["bottlenecks"],
            root_cause_analysis=state[
                "root_cause_analysis"
            ],
            supplier_intelligence=state[
                "supplier_intelligence"
            ],
            policy_intelligence=state[
                "policy_intelligence"
            ],
        )

        if not result["success"]:

            return agent_failure(
                state,
                agent_name,
                result,
                "recommendation_analysis",
            )

        update = agent_success(
            state,
            agent_name,
            "recommendation_analysis",
            result,
        )

        recommendations = result.get(
            "recommendations", []
        )

        approval_required = any(
            item["approval_required"]
            for item in recommendations
        )

        update.update({
            "recommendations": recommendations,

            "validation_result": result.get(
                "validation_result", {}
            ),

            "approval_required": approval_required,

            "approval_status": (
                "PENDING"
                if approval_required
                else "NOT_REQUIRED"
            ),
        })

        return update

    except Exception as error:

        return unexpected_failure(
            state,
            agent_name,
            error,
        )


def prepare_approval(
    state: RecruitmentWorkflowState,
) -> dict:

    try:

        # Retrieve the complete approver response.

        approver_response = get_authorized_approvers(
            client_id=state["client_id"]
        )

        # Validate client scope.

        if (
            approver_response.get("client_id")
            != state["client_id"]
        ):

            raise PermissionError(
                "Approver response client scope mismatch."
            )

        # Extract the actual list of authorized managers.

        approvers = approver_response[
            "authorized_approvers"
        ]

        # Validate the response structure.

        if not isinstance(approvers, list):

            raise ValueError(
                "Invalid authorized approvers response."
            )

        # Ensure at least one authorized manager exists.

        if not approvers:

            return agent_failure(
                state,
                "APPROVAL_PREPARATION",
                {
                    "error": {
                        "code": "NO_AUTHORIZED_APPROVER",
                        "message": (
                            "No authorized MSP "
                            "Operations Manager found."
                        ),
                    },
                },
            )

        # Store only the list of authorized managers
        # in the workflow state.

        return {
            "authorized_approvers": approvers,

            "approval_required": True,
            "approval_status": "PENDING",

            "workflow_status": "AWAITING_APPROVAL",
            "current_stage": "APPROVAL_PREPARED",

            "audit_trail": [
                *state.get("audit_trail", []),
                audit_event(
                    "APPROVAL_PREPARED",
                    "Recommendations prepared "
                    "for human approval.",
                ),
            ],
        }

    except Exception as error:

        return unexpected_failure(
            state,
            "APPROVAL_PREPARATION",
            error,
        )


def handle_advisory_recommendations(
    state: RecruitmentWorkflowState,
) -> dict:

    recommendations = state.get(
        "recommendations", []
    )

    status = (
        "MANUAL_ACTION_REQUIRED"
        if recommendations
        else "NO_VALID_RECOMMENDATIONS"
    )

    return {
        "workflow_status": status,
        "current_stage": status,

        "approval_required": False,
        "approval_status": "NOT_REQUIRED",

        "audit_trail": [
            *state.get("audit_trail", []),
            audit_event(
                status,
                "No automated corrective action "
                "is ready for approval.",
            ),
        ],
    }
