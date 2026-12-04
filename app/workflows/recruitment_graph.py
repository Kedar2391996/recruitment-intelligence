
from langgraph.graph import StateGraph, START, END

from app.workflows.state import (
    RecruitmentWorkflowState,
)

from app.workflows.nodes import (
    initialize_workflow,
    load_requisition,
    detect_bottlenecks,
    prepare_investigation,
    no_action_required,
    finalize_workflow,
)

from app.workflows.agent_nodes import (
    run_root_cause_agent,
    run_supplier_intelligence_agent,
    run_policy_intelligence_agent,
    run_recommendation_agent,
    prepare_approval,
    handle_advisory_recommendations,
)

from app.workflows.approval_nodes import (
    await_human_approval,
)

from app.workflows.execution_nodes import (
    execute_approved_actions,
    evaluate_execution_results,
    finalize_execution_workflow,
)


# --------------------------------------------------
# Conditional routing functions
# --------------------------------------------------

def route_after_loading(state):

    if state["workflow_status"] == "FAILED":
        return "finalize_workflow"

    return "detect_bottlenecks"


def route_after_detection(state):

    if state["workflow_status"] == "FAILED":
        return "finalize_workflow"

    if state.get("bottleneck_count", 0) > 0:
        return "prepare_investigation"

    return "no_action_required"


def route_after_root_cause(state):

    if state["workflow_status"] == "FAILED":
        return "finalize_workflow"

    return "run_supplier_intelligence_agent"


def route_after_supplier_intelligence(state):

    if state["workflow_status"] == "FAILED":
        return "finalize_workflow"

    return "run_policy_intelligence_agent"


def route_after_policy_intelligence(state):

    if state["workflow_status"] == "FAILED":
        return "finalize_workflow"

    return "run_recommendation_agent"


def route_after_recommendation(state):

    if state["workflow_status"] == "FAILED":
        return "finalize_workflow"

    if state.get("approval_required", False):
        return "prepare_approval"

    return "handle_advisory_recommendations"


def route_after_approval_preparation(state):

    if state["workflow_status"] == "FAILED":
        return "finalize_workflow"

    return "await_human_approval"


def route_after_human_approval(state):

    if state["workflow_status"] == "READY_FOR_EXECUTION":
        return "ready_for_execution"

    return "finalize_workflow"


# --------------------------------------------------
# Durable execution boundary
# --------------------------------------------------

def ready_for_execution(
    state: RecruitmentWorkflowState,
) -> dict:

    return {
        "workflow_status": "READY_FOR_EXECUTION",
        "current_stage": "EXECUTION_PENDING",
        "completed_at": None,
    }


# --------------------------------------------------
# Shared base graph
# --------------------------------------------------

def build_base_graph() -> StateGraph:

    graph = StateGraph(
        RecruitmentWorkflowState
    )

    graph.add_node(
        "initialize_workflow",
        initialize_workflow,
    )

    graph.add_node(
        "load_requisition",
        load_requisition,
    )

    graph.add_node(
        "detect_bottlenecks",
        detect_bottlenecks,
    )

    graph.add_node(
        "prepare_investigation",
        prepare_investigation,
    )

    graph.add_node(
        "no_action_required",
        no_action_required,
    )

    graph.add_node(
        "finalize_workflow",
        finalize_workflow,
    )

    graph.add_edge(
        START,
        "initialize_workflow",
    )

    graph.add_edge(
        "initialize_workflow",
        "load_requisition",
    )

    graph.add_conditional_edges(
        "load_requisition",
        route_after_loading,
        {
            "detect_bottlenecks":
                "detect_bottlenecks",

            "finalize_workflow":
                "finalize_workflow",
        },
    )

    graph.add_conditional_edges(
        "detect_bottlenecks",
        route_after_detection,
        {
            "prepare_investigation":
                "prepare_investigation",

            "no_action_required":
                "no_action_required",

            "finalize_workflow":
                "finalize_workflow",
        },
    )

    graph.add_edge(
        "no_action_required",
        "finalize_workflow",
    )

    graph.add_edge(
        "finalize_workflow",
        END,
    )

    return graph


# --------------------------------------------------
# Existing detection-only graph
# --------------------------------------------------

def build_recruitment_graph():

    graph = build_base_graph()

    graph.add_edge(
        "prepare_investigation",
        "finalize_workflow",
    )

    return graph.compile()


# --------------------------------------------------
# Multi-agent graph with durable HITL and execution
# --------------------------------------------------

def build_multi_agent_graph(
    checkpointer=None,
):

    graph = build_base_graph()

    graph.add_node(
        "run_root_cause_agent",
        run_root_cause_agent,
    )

    graph.add_node(
        "run_supplier_intelligence_agent",
        run_supplier_intelligence_agent,
    )

    graph.add_node(
        "run_policy_intelligence_agent",
        run_policy_intelligence_agent,
    )

    graph.add_node(
        "run_recommendation_agent",
        run_recommendation_agent,
    )

    graph.add_node(
        "prepare_approval",
        prepare_approval,
    )

    graph.add_node(
        "handle_advisory_recommendations",
        handle_advisory_recommendations,
    )

    graph.add_edge(
        "prepare_investigation",
        "run_root_cause_agent",
    )

    graph.add_conditional_edges(
        "run_root_cause_agent",
        route_after_root_cause,
        {
            "run_supplier_intelligence_agent":
                "run_supplier_intelligence_agent",

            "finalize_workflow":
                "finalize_workflow",
        },
    )

    graph.add_conditional_edges(
        "run_supplier_intelligence_agent",
        route_after_supplier_intelligence,
        {
            "run_policy_intelligence_agent":
                "run_policy_intelligence_agent",

            "finalize_workflow":
                "finalize_workflow",
        },
    )

    graph.add_conditional_edges(
        "run_policy_intelligence_agent",
        route_after_policy_intelligence,
        {
            "run_recommendation_agent":
                "run_recommendation_agent",

            "finalize_workflow":
                "finalize_workflow",
        },
    )

    graph.add_conditional_edges(
        "run_recommendation_agent",
        route_after_recommendation,
        {
            "prepare_approval":
                "prepare_approval",

            "handle_advisory_recommendations":
                "handle_advisory_recommendations",

            "finalize_workflow":
                "finalize_workflow",
        },
    )

    graph.add_edge(
        "handle_advisory_recommendations",
        "finalize_workflow",
    )

    # Preserve the earlier non-persistent graph
    # for existing orchestration tests.

    if checkpointer is None:

        graph.add_edge(
            "prepare_approval",
            END,
        )

    else:

        # Durable human-in-the-loop nodes

        graph.add_node(
            "await_human_approval",
            await_human_approval,
        )

        graph.add_node(
            "ready_for_execution",
            ready_for_execution,
        )

        # Corrective action execution nodes

        graph.add_node(
            "execute_approved_actions",
            execute_approved_actions,
        )

        graph.add_node(
            "evaluate_execution_results",
            evaluate_execution_results,
        )

        graph.add_node(
            "finalize_execution_workflow",
            finalize_execution_workflow,
        )

        # Approval preparation routing

        graph.add_conditional_edges(
            "prepare_approval",
            route_after_approval_preparation,
            {
                "await_human_approval":
                    "await_human_approval",

                "finalize_workflow":
                    "finalize_workflow",
            },
        )

        # Human approval routing

        graph.add_conditional_edges(
            "await_human_approval",
            route_after_human_approval,
            {
                "ready_for_execution":
                    "ready_for_execution",

                "finalize_workflow":
                    "finalize_workflow",
            },
        )

        # Automatic corrective action execution

        graph.add_edge(
            "ready_for_execution",
            "execute_approved_actions",
        )

        graph.add_edge(
            "execute_approved_actions",
            "evaluate_execution_results",
        )

        graph.add_edge(
            "evaluate_execution_results",
            "finalize_execution_workflow",
        )

        graph.add_edge(
            "finalize_execution_workflow",
            END,
        )

    return graph.compile(
        checkpointer=checkpointer,
    )


# Existing detection-only graph

recruitment_graph = build_recruitment_graph()


# Non-persistent multi-agent graph

multi_agent_graph = build_multi_agent_graph()
