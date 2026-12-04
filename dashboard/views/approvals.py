import pandas as pd
import streamlit as st

from dashboard.api_client import (
    DashboardAPIClient,
    DashboardAPIError,
)

from dashboard.authentication import handle_api_error

from dashboard.views.requisitions import format_label

from dashboard.views.investigations import (
    format_datetime,
    render_sources,
    render_items,
    get_recommendation_execution_status,
)


def get_pending_recommendations(state):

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


def render_recommendation_details(item, sources):

    st.markdown(f"#### {item['title']}")

    c1, c2, c3 = st.columns(3)

    priority = item.get("priority", "UNKNOWN")

    c1.caption("Priority")

    if priority == "CRITICAL":

        c1.error("Critical")

    elif priority == "HIGH":

        c1.warning("High")

    else:

        c1.write(format_label(priority))

    c2.caption("Execution mode")
    c2.write(format_label(item["execution_mode"]))

    c3.caption("Validation status")
    c3.success(format_label(item["validation_status"]))

    st.markdown("**Justification**")
    st.write(item.get("justification", ""))

    st.markdown("**Expected outcome**")
    st.write(item.get("expected_outcome", ""))

    render_items(
        "Risks and considerations",
        item.get("risks", []),
    )

    if item.get("target_supplier_id"):

        st.write(
            "**Target supplier ID:**",
            item["target_supplier_id"],
        )

    if item.get("target_user_id"):

        st.write(
            "**Target user ID:**",
            item["target_user_id"],
        )

    st.markdown("**Supporting policy evidence**")

    render_sources(
        item.get("source_chunk_ids", []),
        sources,
    )


def render_submission_result(result, client):

    state = result.get("state") or {}

    status = result.get(
        "workflow_status",
        "UNKNOWN",
    )

    approval_status = state.get(
        "approval_status",
        "UNKNOWN",
    )

    st.subheader("Approval submission result")

    c1, c2 = st.columns(2)

    c1.metric(
        "Approval status",
        format_label(approval_status),
    )

    c2.metric(
        "Workflow status",
        format_label(status),
    )

    if status == "COMPLETED":

        st.success(
            "Approved corrective actions "
            "completed successfully."
        )

    elif status == "REJECTED":

        st.info(
            "All pending automated recommendations "
            "were rejected. No automated action "
            "was authorized."
        )

    elif status == "PARTIALLY_COMPLETED":

        st.warning(
            "Some approved actions completed. "
            "Review the remaining execution outcomes."
        )

    elif status in {
        "EXECUTION_FAILED",
        "EXECUTION_REVIEW_REQUIRED",
        "EXECUTION_RETRY_PENDING",
    }:

        st.warning(
            "Approval decisions were processed, "
            "but execution requires further attention."
        )

    else:

        st.info(
            f"Current workflow status: "
            f"{format_label(status)}"
        )

    rows = []

    for item in state.get("recommendations", []):

        rows.append({
            "Recommendation": item.get("title"),
            "Approval": format_label(
                item.get("approval_status", "UNKNOWN")
            ),
            "Execution": format_label(
                get_recommendation_execution_status(
                    item,
                    state,
                )
            ),
            "Comments": item.get(
                "approval_comments",
                "",
            ),
        })

    if rows:

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            use_container_width=True,
        )

    execution = state.get("execution_result") or {}

    if execution:

        st.caption(
            "Execution outcomes are recorded separately "
            "from the original recommendation snapshots."
        )

    st.write(
        "**Decision recorded at:**",
        format_datetime(
            state.get("approval_decided_at"),
            client["timezone"],
        ),
    )

    st.caption(
        f"Workflow ID: {result['workflow_id']}"
    )


def render_approval_history(workflows, client):

    st.markdown("#### Previous approval decisions")

    history = [
        item
        for item in workflows
        if item.get("approval_status") in {
            "APPROVED",
            "PARTIALLY_APPROVED",
            "REJECTED",
        }
    ]

    if not history:

        st.info(
            "No previous approval decisions "
            "are available for this client."
        )

        return

    rows = []

    for item in history:

        rows.append({
            "Requisition": item["requisition_code"],
            "Approval": format_label(
                item["approval_status"]
            ),
            "Workflow status": format_label(
                item["workflow_status"]
            ),
            "Recommendations": item[
                "recommendation_count"
            ],
            "Investigation started": format_datetime(
                item.get("started_at"),
                client["timezone"],
            ),
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True,
    )


def render_approvals(
    api: DashboardAPIClient,
    client: dict,
):

    st.title("Approval Center")

    st.caption(
        "Review AI-generated corrective actions "
        "before authorizing automated execution."
    )

    if not client.get("can_approve", False):

        st.error(
            "Only authorized MSP Operations Managers "
            "can access this workspace."
        )

        return

    client_id = client["client_id"]

    result_key = f"approval_result_{client_id}"

    selection_key = f"approval_selection_{client_id}"

    st.button(
        "Refresh approval queue",
        key=f"refresh_approvals_{client_id}",
    )

    try:

        workflows = api.list_workflows(
            client_id,
            limit=200,
        )["workflows"]

        pending = api.list_workflows(
            client_id,
            workflow_status="AWAITING_APPROVAL",
            limit=200,
        )["workflows"]

    except DashboardAPIError as exc:

        handle_api_error(exc)

        return

    approved_count = sum(
        item.get("approval_status") == "APPROVED"
        for item in workflows
    )

    partial_count = sum(
        item.get("approval_status")
        == "PARTIALLY_APPROVED"
        for item in workflows
    )

    rejected_count = sum(
        item.get("approval_status") == "REJECTED"
        for item in workflows
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Awaiting approval", len(pending))
    c2.metric("Fully approved", approved_count)
    c3.metric("Partially approved", partial_count)
    c4.metric("Rejected", rejected_count)

    st.caption(
        "Counts are based on up to 200 recent workflows "
        "and 200 pending approval workflows."
    )

    if st.session_state.get(result_key):

        try:

            latest_result = api.get_workflow(
                client_id,
                st.session_state[result_key],
            )

            with st.container(border=True):

                render_submission_result(
                    latest_result,
                    client,
                )

                if st.button(
                    "Dismiss submission result",
                    key=f"dismiss_approval_{client_id}",
                ):

                    st.session_state.pop(
                        result_key,
                        None,
                    )

                    st.rerun()

        except DashboardAPIError as exc:

            handle_api_error(exc)

            return

    st.markdown("#### Pending approval queue")

    if not pending:

        st.success(
            "No investigations are currently "
            "awaiting approval."
        )

        render_approval_history(
            workflows,
            client,
        )

        return

    pending_by_id = {
        item["workflow_id"]: item
        for item in pending
    }

    rows = []

    for item in pending:

        rows.append({
            "Requisition": item["requisition_code"],
            "Bottlenecks": item["bottleneck_count"],
            "Recommendations": item[
                "recommendation_count"
            ],
            "Requested": format_datetime(
                item.get("started_at"),
                client["timezone"],
            ),
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True,
    )

    if (
        st.session_state.get("approval_client_id")
        == client_id
    ):

        incoming_id = st.session_state.pop(
            "approval_workflow_id",
            None,
        )

        st.session_state.pop(
            "approval_client_id",
            None,
        )

        if incoming_id in pending_by_id:

            st.session_state[selection_key] = (
                incoming_id
            )

    if (
        st.session_state.get(selection_key)
        not in pending_by_id
    ):

        st.session_state.pop(
            selection_key,
            None,
        )

    workflow_id = st.selectbox(
        "Select investigation for approval",
        options=list(pending_by_id),
        format_func=lambda wid: (
            f"{pending_by_id[wid]['requisition_code']} | "
            f"{format_datetime(pending_by_id[wid].get('started_at'), client['timezone'])}"
        ),
        key=selection_key,
    )

    try:

        result = api.get_workflow(
            client_id,
            workflow_id,
        )

    except DashboardAPIError as exc:

        handle_api_error(exc)

        return

    state = result.get("state") or {}

    if (
        result.get("workflow_status")
        != "AWAITING_APPROVAL"
        or not result.get("is_interrupted")
        or state.get("approval_status") != "PENDING"
    ):

        st.warning(
            "This workflow is no longer available "
            "for approval. Refresh the queue."
        )

        return

    recommendations = get_pending_recommendations(
        state
    )

    if not recommendations:

        st.warning(
            "No eligible automated recommendations "
            "were found in this workflow."
        )

        return

    req = state.get("requisition_details") or {}

    sources = (
        state.get("policy_intelligence") or {}
    ).get("sources", [])

    st.divider()

    st.subheader(
        f"{state.get('requisition_code', '')} — "
        f"{req.get('job_title', 'Recruitment investigation')}"
    )

    st.caption(
        f"{len(recommendations)} automated "
        "recommendation(s) require your decision."
    )

    summary = (
        state.get("recommendation_analysis") or {}
    ).get("analysis") or {}

    if summary.get("executive_summary"):

        with st.container(border=True):

            st.markdown("**Investigation summary**")

            st.write(summary["executive_summary"])

    with st.expander("Detected bottlenecks"):

        for item in state.get("bottlenecks", []):

            st.markdown(
                "**"
                + format_label(
                    item.get("bottleneck_type", "")
                )
                + "**"
            )

            st.caption(
                format_label(
                    item.get("severity", "")
                )
            )

            st.write(item.get("description", ""))

    manual = [
        item
        for item in state.get("recommendations", [])
        if item.get("execution_mode") == "MANUAL"
    ]

    if manual:

        with st.expander(
            f"Manual advisory actions ({len(manual)})"
        ):

            st.caption(
                "These actions are not part of the "
                "automated approval submission. "
                "Follow applicable organizational "
                "authorization procedures."
            )

            for item in manual:

                st.write(
                    "**" + item["title"] + "**"
                )

                st.write(
                    item.get("justification", "")
                )

    st.markdown("#### Review corrective actions")

    st.info(
        "Approve or reject every pending automated "
        "recommendation. Approved actions will undergo "
        "fresh business-rule validation before execution."
    )

    decisions = []

    errors = []

    checkpoint = result.get(
        "checkpoint_id",
        "unknown",
    )

    with st.form(
        key=f"approval_form_{workflow_id}_{checkpoint}"
    ):

        for index, item in enumerate(
            recommendations,
            start=1,
        ):

            recommendation_id = item[
                "recommendation_id"
            ]

            with st.container(border=True):

                st.caption(
                    f"Recommendation {index} "
                    f"of {len(recommendations)}"
                )

                render_recommendation_details(
                    item,
                    sources,
                )

                st.divider()

                decision = st.radio(
                    "Your decision",
                    options=[
                        "SELECT",
                        "APPROVED",
                        "REJECTED",
                    ],
                    format_func=lambda value: {
                        "SELECT": "Select decision",
                        "APPROVED": "Approve",
                        "REJECTED": "Reject",
                    }[value],
                    horizontal=True,
                    key=(
                        f"decision_{workflow_id}_"
                        f"{checkpoint}_{recommendation_id}"
                    ),
                )

                comments = st.text_area(
                    "Decision comments",
                    placeholder=(
                        "Required when rejecting. "
                        "Optional when approving."
                    ),
                    max_chars=2000,
                    key=(
                        f"comments_{workflow_id}_"
                        f"{checkpoint}_{recommendation_id}"
                    ),
                ).strip()

                if decision == "SELECT":

                    errors.append(
                        f"Recommendation {index}: "
                        "select a decision."
                    )

                elif (
                    decision == "REJECTED"
                    and not comments
                ):

                    errors.append(
                        f"Recommendation {index}: "
                        "provide a rejection reason."
                    )

                decisions.append({
                    "recommendation_id": recommendation_id,
                    "decision": decision,
                    "comments": comments,
                })

        confirmed = st.checkbox(
            "I have reviewed all recommendations and "
            "authorize execution of the approved actions.",
            key=f"confirm_approval_{workflow_id}_{checkpoint}",
        )

        submitted = st.form_submit_button(
            "Submit approval decisions",
            type="primary",
            use_container_width=True,
        )

    if submitted:

        if not confirmed:

            errors.append(
                "Confirm your authorization "
                "before submitting."
            )

        if errors:

            for error in errors:

                st.error(error)

            return

        try:

            with st.spinner(
                "Recording approval decisions, "
                "revalidating business conditions "
                "and processing approved actions..."
            ):

                latest = api.get_workflow(
                    client_id,
                    workflow_id,
                )

                if (
                    latest.get("checkpoint_id")
                    != checkpoint
                    or latest.get("workflow_status")
                    != "AWAITING_APPROVAL"
                    or not latest.get("is_interrupted")
                ):

                    st.warning(
                        "The workflow changed while "
                        "you were reviewing it. "
                        "Refresh the queue before submitting."
                    )

                    return

                latest_pending = (
                    get_pending_recommendations(
                        latest.get("state") or {}
                    )
                )

                expected_ids = {
                    item["recommendation_id"]
                    for item in latest_pending
                }

                submitted_ids = {
                    item["recommendation_id"]
                    for item in decisions
                }

                if expected_ids != submitted_ids:

                    st.error(
                        "Pending recommendations changed. "
                        "Refresh the queue and review again."
                    )

                    return

                response = api.submit_approval(
                    client_id,
                    workflow_id,
                    decisions,
                )

            st.session_state[result_key] = (
                response["workflow_id"]
            )

            st.rerun()

        except DashboardAPIError as exc:

            handle_api_error(exc)

            st.warning(
                "Refresh the approval queue and inspect "
                "the workflow before retrying. "
                "The previous request may already "
                "have been processed."
            )

            return

    st.divider()

    render_approval_history(
        workflows,
        client,
    )