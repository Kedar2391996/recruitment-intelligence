import streamlit as st

from dashboard.api_client import DashboardAPIError
from dashboard.authentication import handle_api_error

from dashboard.components.workflow_utils import (
    format_status,
    format_timestamp,
    render_table,
    select_workflow,
)


def render_execution_history(api, client):

    client_id = client["client_id"]
    timezone = client.get("timezone", "Asia/Kolkata")

    st.title("Execution History")

    st.caption(
        "Monitor approved corrective actions, "
        "external system outcomes and execution failures."
    )

    st.button(
        "Refresh execution history",
        key="refresh_execution_history",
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

    execution_workflows = [
        item
        for item in workflows
        if item.get("approval_status") in {
            "APPROVED",
            "PARTIALLY_APPROVED",
        }
    ]

    if not execution_workflows:

        st.info(
            "No approved corrective action workflows "
            "are available for this client."
        )
        return

    st.caption(
        "Showing approved workflows from up to "
        "200 recent client investigations."
    )

    requisition_codes = sorted({
        item["requisition_code"]
        for item in execution_workflows
    })

    statuses = sorted({
        item["workflow_status"]
        for item in execution_workflows
    })

    col1, col2 = st.columns(2)

    with col1:

        selected_requisition = st.selectbox(
            "Filter by requisition",
            ["All"] + requisition_codes,
            key=f"execution_req_{client_id}",
        )

    with col2:

        selected_status = st.selectbox(
            "Filter by workflow status",
            ["All"] + statuses,
            format_func=format_status,
            key=f"execution_status_{client_id}",
        )

    filtered = [
        item
        for item in execution_workflows
        if (
            selected_requisition == "All"
            or item["requisition_code"] == selected_requisition
        )
        and (
            selected_status == "All"
            or item["workflow_status"] == selected_status
        )
    ]

    st.subheader("Approved workflows")

    render_table([
        {
            "Requisition": item["requisition_code"],
            "Approval": format_status(
                item["approval_status"]
            ),
            "Workflow status": format_status(
                item["workflow_status"]
            ),
            "Recommendations": item.get(
                "recommendation_count", 0
            ),
            "Started": format_timestamp(
                item.get("started_at"), timezone
            ),
            "Completed": format_timestamp(
                item.get("completed_at"), timezone
            ),
        }
        for item in filtered
    ])

    selected = select_workflow(
        filtered,
        client,
        "execution",
    )

    if not selected:
        return

    workflow_id = selected["workflow_id"]

    try:

        response = api.get_execution_results(
            client_id,
            workflow_id,
        )

        workflow = api.get_workflow(
            client_id,
            workflow_id,
        )

    except DashboardAPIError as exc:

        handle_api_error(exc)
        return

    state = workflow.get("state", {})

    result = response.get("execution_result")

    st.divider()

    st.subheader(
        f"{selected['requisition_code']} — Execution results"
    )

    st.caption(f"Workflow ID: {workflow_id}")

    st.write(
        "Workflow status:",
        format_status(response.get("workflow_status")),
    )

    if result is None:

        st.warning(
            "Approval has been recorded, but execution "
            "results are not available yet."
        )
        return

    pending_count = (
        result.get("retry_pending_count", 0)
        + result.get("in_progress_count", 0)
        + result.get("outcome_unknown_count", 0)
    )

    failed_count = (
        result.get("failed_count", 0)
        + result.get("blocked_count", 0)
    )

    columns = st.columns(4)

    columns[0].metric(
        "Approved actions",
        result.get("approved_action_count", 0),
    )

    columns[1].metric(
        "Succeeded",
        result.get("succeeded_count", 0),
    )

    columns[2].metric(
        "Failed / blocked",
        failed_count,
    )

    columns[3].metric(
        "Pending / unknown",
        pending_count,
    )

    st.caption(
        "Metrics apply to the selected workflow."
    )

    if response.get("workflow_status") == "COMPLETED":

        st.success(
            "Approved automated corrective actions "
            "completed successfully."
        )

    elif pending_count:

        st.warning(
            "One or more actions require further "
            "execution or outcome reconciliation."
        )

    elif failed_count:

        st.error(
            "One or more corrective actions "
            "failed or were blocked."
        )

    recommendations = {
        item["recommendation_id"]: item
        for item in state.get("recommendations", [])
    }

    execution_statuses = result.get(
        "recommendation_execution_statuses", {}
    )

    st.subheader("Recommendation outcomes")

    render_table([
        {
            "Recommendation": item.get("title"),
            "Action": format_status(
                item.get("action_type")
            ),
            "Approval": format_status(
                item.get("approval_status")
            ),
            "Execution": format_status(
                execution_statuses.get(
                    recommendation_id, {}
                ).get(
                    "execution_status",
                    item.get("execution_status"),
                )
            ),
        }
        for recommendation_id, item
        in recommendations.items()
    ])

    st.subheader("Automated action details")

    executions = result.get("executions", [])

    if not executions:

        st.info("No automated execution records available.")

    for execution in executions:

        recommendation = recommendations.get(
            execution.get("recommendation_id"), {}
        )

        outcome = execution.get("execution_result") or {}

        status = execution.get("execution_status")

        with st.container(border=True):

            st.markdown(
                f"**{format_status(execution.get('action_type'))}**"
            )

            st.write(recommendation.get("title", ""))

            if status == "SUCCEEDED":

                st.success("Execution succeeded")

            elif status in {"FAILED", "BLOCKED"}:

                st.error(format_status(status))

            else:

                st.warning(format_status(status))

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Execution ID",
                execution.get("execution_id", "—"),
            )

            col2.metric(
                "Attempts",
                execution.get("attempt_count", 0),
            )

            col3.metric(
                "Maximum attempts",
                execution.get("max_attempts", 0),
            )

            st.write(
                "Approved by user:",
                execution.get("approved_by"),
            )

            if execution.get("target_user_id") is not None:

                st.write(
                    "Target user ID:",
                    execution["target_user_id"],
                )

            if execution.get("target_supplier_id") is not None:

                st.write(
                    "Target supplier ID:",
                    execution["target_supplier_id"],
                )

            st.write(
                "Started:",
                format_timestamp(
                    execution.get("started_at"),
                    timezone,
                ),
            )

            st.write(
                "Completed:",
                format_timestamp(
                    execution.get("completed_at"),
                    timezone,
                ),
            )

            if outcome.get("notification_id") is not None:

                st.markdown("**Notification outcome**")

                st.write(
                    "Notification ID:",
                    outcome["notification_id"],
                )

                st.write(
                    "Delivery status:",
                    format_status(
                        outcome.get("delivery_status")
                    ),
                )

                st.write(
                    "Channel:",
                    outcome.get("notification_channel"),
                )

                if outcome.get("notification_channel") == "MOCK":

                    st.caption(
                        "Simulated notification delivery. "
                        "No real email was sent."
                    )

            if outcome.get("broadcast_id") is not None:

                st.markdown("**Supplier broadcast outcome**")

                st.write(
                    "Broadcast ID:",
                    outcome["broadcast_id"],
                )

                st.write(
                    "Broadcast round:",
                    outcome.get("broadcast_round", "—"),
                )

            if execution.get("last_error_code"):

                st.error(
                    f"{execution['last_error_code']}: "
                    f"{execution.get('last_error_message', '')}"
                )

            if execution.get("next_retry_at"):

                st.write(
                    "Next retry eligible at:",
                    format_timestamp(
                        execution["next_retry_at"],
                        timezone,
                    ),
                )

            with st.expander("Technical execution details"):

                st.write(
                    "Idempotency key:",
                    execution.get("idempotency_key"),
                )

                st.write(
                    "Recommendation ID:",
                    execution.get("recommendation_id"),
                )

                st.json(outcome)

    if result.get("errors"):

        st.subheader("Execution errors")

        for error in result["errors"]:
            st.write(error)

    st.info(
        "Successful corrective action execution does not "
        "necessarily mean the recruitment bottleneck "
        "has been resolved."
    )