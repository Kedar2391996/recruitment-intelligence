import streamlit as st

from dashboard.api_client import DashboardAPIError
from dashboard.authentication import handle_api_error

from dashboard.components.workflow_utils import (
    format_status,
    format_timestamp,
    render_table,
    select_workflow,
)


def render_audit_trail(api, client):

    client_id = client["client_id"]
    timezone = client.get("timezone", "Asia/Kolkata")

    st.title("Audit Trail")

    st.caption(
        "Trace recruitment investigations, human decisions "
        "and durable workflow checkpoints."
    )

    st.button(
        "Refresh audit trail",
        key="refresh_audit_trail",
    )

    try:

        response = api.list_workflows(
            client_id,
            limit=200,
        )

    except DashboardAPIError as exc:

        handle_api_error(exc)
        return

    workflows = response.get("workflows", [])

    if not workflows:

        st.info("No investigation history for this client.")
        return

    st.caption(
        "Showing up to 200 recent client workflows."
    )

    requisition_codes = sorted({
        item["requisition_code"]
        for item in workflows
    })

    selected_requisition = st.selectbox(
        "Filter by requisition",
        ["All"] + requisition_codes,
        key=f"audit_req_{client_id}",
    )

    filtered = [
        item
        for item in workflows
        if (
            selected_requisition == "All"
            or item["requisition_code"] == selected_requisition
        )
    ]

    selected = select_workflow(
        filtered,
        client,
        "audit",
    )

    if not selected:
        return

    workflow_id = selected["workflow_id"]

    try:

        workflow = api.get_workflow(
            client_id,
            workflow_id,
        )

        history = api.get_workflow_history(
            client_id,
            workflow_id,
            limit=200,
        )

    except DashboardAPIError as exc:

        handle_api_error(exc)
        return

    state = workflow.get("state", {})

    events = state.get("audit_trail", [])

    decisions = state.get("approval_decisions", [])

    checkpoints = history.get("checkpoints", [])

    recommendations = {
        item["recommendation_id"]: item
        for item in state.get("recommendations", [])
    }

    st.divider()

    st.subheader(
        f"{selected['requisition_code']} — Workflow audit"
    )

    st.caption(f"Workflow ID: {workflow_id}")

    columns = st.columns(4)

    columns[0].metric(
        "Audit events",
        len(events),
    )

    columns[1].metric(
        "Approval decisions",
        len(decisions),
    )

    columns[2].metric(
        "Checkpoints retrieved",
        len(checkpoints),
    )

    columns[3].metric(
        "Workflow status",
        format_status(
            workflow.get("workflow_status")
        ),
    )

    st.write(
        "Trigger:",
        format_status(state.get("trigger_type")),
    )

    st.write(
        "Current stage:",
        format_status(workflow.get("current_stage")),
    )

    st.write(
        "Started:",
        format_timestamp(
            state.get("started_at"),
            timezone,
        ),
    )

    st.write(
        "Completed:",
        format_timestamp(
            state.get("completed_at"),
            timezone,
        ),
    )

    selected_tab = st.radio(
        "Audit evidence",
        [
            "Workflow timeline",
            "Approval decisions",
            "LangGraph checkpoints",
            "Errors and warnings",
        ],
        horizontal=True,
        key=f"audit_tab_{client_id}",
    )

    if selected_tab == "Workflow timeline":

        st.subheader("Business event timeline")

        if not events:

            st.info("No audit events recorded.")

        for index, event in enumerate(events, start=1):

            with st.container(border=True):

                st.markdown(
                    f"**{index:02d}. "
                    f"{format_status(event.get('stage'))}**"
                )

                st.caption(
                    format_timestamp(
                        event.get("timestamp"),
                        timezone,
                    )
                )

                st.write(event.get("message", ""))

    elif selected_tab == "Approval decisions":

        st.subheader("Human approval history")

        st.write(
            "Overall approval status:",
            format_status(state.get("approval_status")),
        )

        render_table([
            {
                "Recommendation": recommendations.get(
                    decision.get("recommendation_id"), {}
                ).get(
                    "title",
                    decision.get("recommendation_id"),
                ),
                "Decision": format_status(
                    decision.get("decision")
                ),
                "Decided by user": decision.get(
                    "decided_by"
                ),
                "Comments": decision.get("comments", ""),
                "Decision time": format_timestamp(
                    decision.get("decided_at"),
                    timezone,
                ),
            }
            for decision in decisions
        ])

        if not decisions:

            st.caption(
                "No human approval decisions have "
                "been recorded for this workflow."
            )

    elif selected_tab == "LangGraph checkpoints":

        st.subheader("Durable checkpoint history")

        st.caption(
            "Showing up to 200 persisted checkpoints "
            "in chronological order. Raw checkpoint "
            "metadata is not exposed."
        )

        render_table([
            {
                "Checkpoint ID": item.get("checkpoint_id"),
                "Created": format_timestamp(
                    item.get("created_at"),
                    timezone,
                ),
                "Workflow status": format_status(
                    item.get("workflow_status")
                ),
                "Stage": format_status(
                    item.get("current_stage")
                ),
                "Next nodes": ", ".join(
                    item.get("next_nodes") or []
                ) or "—",
            }
            for item in reversed(checkpoints)
        ])

        st.write(
            "Latest checkpoint:",
            workflow.get("checkpoint_id", "—"),
        )

        st.write(
            "Currently interrupted:",
            "Yes" if workflow.get("is_interrupted") else "No",
        )

        st.write(
            "Pending nodes:",
            ", ".join(
                workflow.get("next_nodes") or []
            ) or "None",
        )

    else:

        st.subheader("Workflow errors and warnings")

        errors = state.get("errors", [])
        warnings = state.get("warnings", [])

        if not errors and not warnings:

            st.success(
                "No workflow-level errors or warnings recorded."
            )

        for error in errors:

            st.error("Workflow error")
            st.write(error)

        for warning in warnings:

            st.warning(str(warning))