import pandas as pd
import streamlit as st

from dashboard.api_client import (
    DashboardAPIClient,
    DashboardAPIError,
)

from dashboard.authentication import handle_api_error

from dashboard.views.requisitions import format_label


AGENTS = {
    "ROOT_CAUSE": "Root Cause Agent",
    "SUPPLIER_INTELLIGENCE": "Supplier Intelligence Agent",
    "POLICY_INTELLIGENCE": "Policy Intelligence Agent",
    "RECOMMENDATION": "Recommendation Agent",
}


def format_datetime(value, timezone):

    if not value:
        return "Not available"

    return (
        pd.to_datetime(value, utc=True)
        .tz_convert(timezone)
        .strftime("%d %b %Y, %I:%M %p")
    )


def render_items(title, items):

    if not items:
        return

    st.markdown(f"**{title}**")

    for item in items:
        st.write("• " + str(item))


def render_agent_statuses(state):

    st.markdown("#### Multi-agent orchestration")

    statuses = state.get("agent_statuses", {})

    columns = st.columns(4)

    for column, (key, name) in zip(
        columns,
        AGENTS.items(),
    ):

        with column:

            with st.container(border=True):

                st.markdown(f"**{name}**")

                status = statuses.get(
                    key,
                    "NOT_RUN",
                )

                if status == "COMPLETED":

                    st.success("Completed")

                elif status == "FAILED":

                    st.error("Failed")

                elif status == "SKIPPED":

                    st.info("Not required")

                else:

                    st.caption(format_label(status))


def render_sources(source_ids, sources):

    sources_by_id = {
        item["chunk_id"]: item
        for item in sources
    }

    for source_id in source_ids:

        source = sources_by_id.get(source_id)

        if not source:

            st.caption(
                f"Source chunk #{source_id} "
                "— excerpt unavailable in this snapshot."
            )

            continue

        title = source.get(
            "document_title",
            "Policy document",
        )

        with st.expander(
            f"{title} — Source #{source_id}"
        ):

            st.caption(
                f"Document: {source.get('document_code', 'N/A')} | "
                f"Version: {source.get('version', 'N/A')}"
            )

            st.write(
                "**Section:**",
                source.get("section_title", "N/A"),
            )

            st.write(
                "**Effective from:**",
                source.get("effective_from", "N/A"),
            )

            if source.get("page_number") is not None:

                st.write(
                    "**Page:**",
                    source["page_number"],
                )

            st.text(
                source.get(
                    "chunk_text",
                    "Excerpt unavailable.",
                )
            )

            st.caption(
                source.get("source_filename", "")
            )


def render_root_cause(state):

    result = state.get("root_cause_analysis") or {}

    analysis = result.get("analysis") or {}

    if not analysis:

        st.info(
            "Root cause analysis is not available "
            "for this investigation."
        )

        return

    st.markdown("#### Executive summary")

    st.write(analysis.get("executive_summary", ""))

    st.markdown("#### Root cause findings")

    for index, finding in enumerate(
        analysis.get("findings", []),
        start=1,
    ):

        with st.container(border=True):

            st.markdown(f"**Finding {index}**")

            cause_type = finding.get(
                "cause_type",
                "UNKNOWN",
            )

            st.caption(
                f"Agent classification: "
                f"{format_label(cause_type)}"
            )

            st.write(finding.get("finding", ""))

            st.markdown("**Business impact**")

            st.write(
                finding.get("business_impact", "")
            )

            render_items(
                "Supporting evidence",
                finding.get("supporting_evidence", []),
            )

            with st.expander("Linked bottlenecks"):

                for key in finding.get(
                    "bottleneck_keys",
                    [],
                ):

                    st.code(key)

    investigations = analysis.get(
        "investigations",
        [],
    )

    if investigations:

        st.markdown("#### Further investigation")

        for item in investigations:

            st.write(
                "**" + format_label(
                    item["investigation_type"]
                ) + ":**",
                item["reason"],
            )

    render_items(
        "Information gaps",
        analysis.get("information_gaps", []),
    )


def render_supplier_intelligence(state):

    result = state.get(
        "supplier_intelligence"
    ) or {}

    if result.get("status") == "NOT_REQUIRED":

        st.info(
            "Supplier investigation was not required "
            "for the detected bottlenecks."
        )

        return

    analysis = result.get("analysis") or {}

    if not analysis:

        st.info(
            "Supplier intelligence is not available."
        )

        return

    st.write(analysis.get("executive_summary", ""))

    suppliers = (
        result.get("evidence") or {}
    ).get("suppliers", [])

    suppliers_by_id = {
        item["supplier_id"]: item
        for item in suppliers
    }

    rows = []

    for supplier in suppliers:

        external = supplier.get(
            "external_availability"
        ) or {}

        availability = (
            external.get("data") or {}
            if external.get("success")
            else {}
        )

        performance = supplier.get(
            "historical_performance"
        ) or {}

        rows.append({
            "Supplier": supplier.get("supplier_name"),
            "Category": format_label(
                supplier.get("supplier_category", "")
            ),
            "Available candidates": availability.get(
                "available_candidates"
            ),
            "Estimated submission (hours)": availability.get(
                "estimated_submission_hours"
            ),
            "Accepting requests": availability.get(
                "accepting_new_requests"
            ),
            "Historical bids": performance.get(
                "total_bids"
            ),
            "Selected candidates": performance.get(
                "selected_candidates"
            ),
        })

    if rows:

        st.markdown("#### Supplier comparison")

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            use_container_width=True,
        )

        st.caption(
            "Historical investigation snapshot. "
            "Availability is supplied by the external "
            "mock VMS and does not guarantee submission."
        )

    potential_ids = analysis.get(
        "potential_additional_supplier_ids",
        [],
    )

    if potential_ids:

        names = [

            suppliers_by_id.get(
                supplier_id, {}
            ).get(
                "supplier_name",
                f"Supplier #{supplier_id}",
            )

            for supplier_id in potential_ids
        ]

        st.info(
            "Potential additional suppliers: "
            + ", ".join(names)
        )

    st.markdown("#### Supplier assessments")

    for assessment in analysis.get(
        "supplier_assessments",
        [],
    ):

        supplier_id = assessment["supplier_id"]

        supplier = suppliers_by_id.get(
            supplier_id,
            {},
        )

        name = supplier.get(
            "supplier_name",
            f"Supplier #{supplier_id}",
        )

        suitability = format_label(
            assessment.get("suitability", "UNKNOWN")
        )

        with st.expander(
            f"{name} — {suitability}"
        ):

            st.write(
                assessment.get("assessment", "")
            )

            render_items(
                "Strengths",
                assessment.get("strengths", []),
            )

            render_items(
                "Potential constraints",
                assessment.get(
                    "potential_constraints",
                    [],
                ),
            )

            render_items(
                "Limitations",
                assessment.get("limitations", []),
            )

    render_items(
        "Information gaps",
        analysis.get("information_gaps", []),
    )


def render_policy_intelligence(state):

    result = state.get(
        "policy_intelligence"
    ) or {}

    analysis = result.get("analysis") or {}

    if not analysis:

        st.info("Policy intelligence is not available.")

        return

    sources = result.get("sources", [])

    findings = analysis.get("policy_findings", [])

    evidence = result.get("evidence") or {}

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Policy findings",
        len(findings),
    )

    c2.metric(
        "Attributed sources",
        len(sources),
    )

    c3.metric(
        "Retrieval queries",
        len(evidence.get("retrieval_log", [])),
    )

    st.write(analysis.get("executive_summary", ""))

    st.markdown("#### Applicable policy findings")

    for index, finding in enumerate(
        findings,
        start=1,
    ):

        with st.container(border=True):

            st.markdown(f"**Policy finding {index}**")

            st.caption(
                format_label(
                    finding.get("applicability", "")
                )
            )

            st.write(
                finding.get("policy_statement", "")
            )

            st.markdown("**Business implication**")

            st.write(
                finding.get("business_implication", "")
            )

            render_sources(
                finding.get("source_chunk_ids", []),
                sources,
            )

    render_items(
        "Approval requirements",
        analysis.get("approval_requirements", []),
    )

    render_items(
        "Policy restrictions",
        analysis.get("restrictions", []),
    )

    render_items(
        "Information gaps",
        analysis.get("information_gaps", []),
    )

    retrieval_log = evidence.get(
        "retrieval_log",
        [],
    )

    if retrieval_log:

        with st.expander("RAG retrieval diagnostics"):

            st.dataframe(
                pd.DataFrame([
                    {
                        "Search query": item.get("query"),
                        "Retrieval mode": item.get(
                            "retrieval_mode"
                        ),
                        "Results": item.get(
                            "result_count"
                        ),
                    }
                    for item in retrieval_log
                ]),
                hide_index=True,
                use_container_width=True,
            )


def get_recommendation_execution_status(
    recommendation,
    state,
):

    recommendation_id = recommendation[
        "recommendation_id"
    ]

    execution_result = (
        state.get("execution_result") or {}
    )

    statuses = execution_result.get(
        "recommendation_execution_statuses",
        {},
    )

    recorded = statuses.get(
        recommendation_id,
        {},
    )

    if recorded.get("execution_status"):

        return recorded["execution_status"]

    for execution in execution_result.get(
        "executions",
        [],
    ):

        if (
            execution.get("recommendation_id")
            == recommendation_id
        ):

            return execution.get(
                "execution_status",
                "UNKNOWN",
            )

    return recommendation.get(
        "execution_status",
        "NOT_STARTED",
    )


def render_recommendations(state):

    result = state.get(
        "recommendation_analysis"
    ) or {}

    analysis = result.get("analysis") or {}

    recommendations = state.get(
        "recommendations",
        [],
    )

    validation = state.get(
        "validation_result"
    ) or {}

    sources = (
        state.get("policy_intelligence") or {}
    ).get("sources", [])

    if analysis.get("executive_summary"):

        st.write(analysis["executive_summary"])

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Validated recommendations",
        validation.get(
            "valid_count",
            len(recommendations),
        ),
    )

    c2.metric(
        "Automated actions",
        sum(
            item.get("execution_mode") == "AUTOMATED"
            for item in recommendations
        ),
    )

    c3.metric(
        "Manual actions",
        sum(
            item.get("execution_mode") == "MANUAL"
            for item in recommendations
        ),
    )

    if not recommendations:

        st.info(
            "No validated recommendations "
            "are available for this investigation."
        )

    for index, item in enumerate(
        recommendations,
        start=1,
    ):

        with st.container(border=True):

            st.markdown(
                f"#### {index}. {item['title']}"
            )

            c1, c2, c3 = st.columns(3)

            c1.caption("Priority")

            c1.write(
                format_label(item["priority"])
            )

            c2.caption("Execution mode")

            c2.write(
                format_label(item["execution_mode"])
            )

            c3.caption("Validation")

            c3.write(
                format_label(item["validation_status"])
            )

            st.markdown("**Justification**")

            st.write(item["justification"])

            st.markdown("**Expected outcome**")

            st.write(item["expected_outcome"])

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

            st.divider()

            approval_col, execution_col = st.columns(2)

            approval_col.caption("Approval status")

            approval_col.write(
                format_label(item["approval_status"])
            )

            execution_status = (
                get_recommendation_execution_status(
                    item,
                    state,
                )
            )

            execution_col.caption("Execution status")

            if execution_status == "SUCCEEDED":

                execution_col.success("Succeeded")

            elif execution_status in {
                "FAILED",
                "BLOCKED",
                "OUTCOME_UNKNOWN",
            }:

                execution_col.error(
                    format_label(execution_status)
                )

            else:

                execution_col.write(
                    format_label(execution_status)
                )

            if item.get("approval_comments"):

                st.write(
                    "**Manager comments:**",
                    item["approval_comments"],
                )

            st.markdown("**Policy references**")

            render_sources(
                item.get("source_chunk_ids", []),
                sources,
            )

    rejected_count = validation.get(
        "rejected_count",
        0,
    )

    if rejected_count:

        st.warning(
            f"{rejected_count} AI-generated proposals "
            "were rejected by business-rule validation."
        )

    render_items(
        "Information gaps",
        analysis.get("information_gaps", []),
    )


def open_approval_center(client_id, workflow_id):

    st.session_state["approval_client_id"] = client_id

    st.session_state["approval_workflow_id"] = (
        workflow_id
    )

    st.session_state["selected_page"] = (
        "Approval Center"
    )


def render_investigation_result(result, client):

    state = result.get("state") or {}

    workflow_id = result["workflow_id"]

    status = result["workflow_status"]

    req = state.get("requisition_details") or {}

    st.divider()

    st.subheader(
        f"{state.get('requisition_code', '')} — "
        f"{req.get('job_title', 'Investigation')}"
    )

    st.caption(
        "Persisted investigation snapshot | "
        + format_datetime(
            state.get("started_at"),
            client["timezone"],
        )
    )

    if status == "AWAITING_APPROVAL":

        st.warning(
            "Investigation completed. "
            "Corrective actions require human approval."
        )

    elif status == "COMPLETED":

        st.success("Workflow completed successfully.")

    elif status in {
        "FAILED",
        "EXECUTION_FAILED",
    }:

        st.error(
            f"Workflow status: {format_label(status)}"
        )

    else:

        st.info(
            f"Workflow status: {format_label(status)}"
        )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Detected bottlenecks",
        state.get("bottleneck_count", 0),
    )

    c2.metric(
        "Completed agents",
        sum(
            value == "COMPLETED"
            for key, value in state.get(
                "agent_statuses",
                {},
            ).items()
            if key in AGENTS
        ),
    )

    c3.metric(
        "Recommendations",
        len(state.get("recommendations", [])),
    )

    c4.metric(
        "Approval status",
        format_label(
            state.get("approval_status", "NOT_REQUIRED")
        ),
    )

    render_agent_statuses(state)

    for error in state.get("errors", []):

        st.error(
            f"{format_label(error.get('stage', 'Workflow'))}: "
            f"{error.get('message', 'Processing failed.')}"
        )

    for warning in state.get("warnings", []):

        st.warning(str(warning))

    section = st.radio(
        "Investigation findings",
        options=[
            "Bottlenecks",
            "Root cause",
            "Supplier intelligence",
            "Policy intelligence",
            "Recommendations",
        ],
        horizontal=True,
        key=f"investigation_section_{workflow_id}",
    )

    with st.container(border=True):

        if section == "Bottlenecks":

            bottlenecks = state.get(
                "bottlenecks",
                [],
            )

            if not bottlenecks:

                st.info(
                    "No bottlenecks are recorded "
                    "in this investigation."
                )

            for item in bottlenecks:

                st.markdown(
                    "**"
                    + format_label(item["bottleneck_type"])
                    + "**"
                )

                st.caption(
                    f"{format_label(item['severity'])} | "
                    f"{format_label(item['responsible_party'])}"
                )

                st.write(item["description"])

                st.divider()

        elif section == "Root cause":

            render_root_cause(state)

        elif section == "Supplier intelligence":

            render_supplier_intelligence(state)

        elif section == "Policy intelligence":

            render_policy_intelligence(state)

        elif section == "Recommendations":

            render_recommendations(state)

    if status == "AWAITING_APPROVAL":

        if client["can_approve"]:

            st.button(
                "Review in Approval Center",
                type="primary",
                use_container_width=True,
                key=f"approval_nav_{workflow_id}",
                on_click=open_approval_center,
                args=(
                    client["client_id"],
                    workflow_id,
                ),
            )

        else:

            st.info(
                "An authorized MSP Operations Manager "
                "must review these recommendations."
            )

    with st.expander("Investigation metadata"):

        st.write("**Workflow ID:**", workflow_id)

        st.write(
            "**Trigger:**",
            format_label(
                state.get("trigger_type", "UNKNOWN")
            ),
        )

        st.write(
            "**Current stage:**",
            format_label(result["current_stage"]),
        )

        st.write(
            "**Checkpoint ID:**",
            result.get("checkpoint_id"),
        )

        st.write(
            "**Completed at:**",
            format_datetime(
                state.get("completed_at"),
                client["timezone"],
            ),
        )

        for key in [
            "root_cause_analysis",
            "supplier_intelligence",
            "policy_intelligence",
            "recommendation_analysis",
        ]:

            agent_result = state.get(key) or {}

            if agent_result.get("model"):

                st.caption(
                    f"{format_label(key)}: "
                    f"{agent_result['model']} | "
                    f"Fallback used: "
                    f"{agent_result.get('fallback_used', False)}"
                )


def render_investigations(
    api: DashboardAPIClient,
    client: dict,
):

    client_id = client["client_id"]

    st.title("AI recruitment intelligence")

    st.caption(
        "Investigate recruitment bottlenecks using "
        "specialized AI agents and client policy evidence."
    )

    try:

        requisitions = api.list_requisitions(
            client_id
        )["requisitions"]

        workflows = api.list_workflows(
            client_id,
            limit=200,
        )["workflows"]

    except DashboardAPIError as exc:

        handle_api_error(exc)

        return

    open_requisitions = {
        item["requisition_code"]: item
        for item in requisitions
        if item["requisition_status"] == "OPEN"
    }

    workflow_key = (
        f"active_investigation_{client_id}"
    )

    with st.container(border=True):

        st.markdown("#### Start a new investigation")

        if not open_requisitions:

            st.info(
                "No open requisitions are available "
                "for a new investigation."
            )

        else:

            selection_key = (
                f"investigation_req_{client_id}"
            )

            incoming_code = None

            if (
                st.session_state.get(
                    "investigation_client_id"
                )
                == client_id
            ):

                incoming_code = st.session_state.pop(
                    "investigation_requisition_code",
                    None,
                )

                st.session_state.pop(
                    "investigation_client_id",
                    None,
                )

            if incoming_code in open_requisitions:

                st.session_state[selection_key] = (
                    incoming_code
                )

            if (
                st.session_state.get(selection_key)
                not in open_requisitions
            ):

                st.session_state.pop(
                    selection_key,
                    None,
                )

            selected_code = st.selectbox(
                "Select requisition",
                options=list(open_requisitions),
                format_func=lambda code: (
                    f"{code} — "
                    f"{open_requisitions[code]['job_title']}"
                ),
                key=selection_key,
            )

            unresolved_statuses = {
                "RUNNING",
                "AWAITING_APPROVAL",
                "READY_FOR_EXECUTION",
                "EXECUTION_IN_PROGRESS",
                "EXECUTION_RETRY_PENDING",
                "EXECUTION_REVIEW_REQUIRED",
            }

            unresolved = [
                item
                for item in workflows
                if (
                    item["requisition_code"]
                    == selected_code
                    and (
                        item["workflow_status"]
                        in unresolved_statuses
                        or item.get("is_interrupted")
                    )
                )
            ]

            if unresolved:

                st.warning(
                    "An unresolved investigation already "
                    "exists for this requisition. "
                    "Review the existing workflow first."
                )

            st.caption(
                "The investigation may take several "
                "minutes. No corrective action is "
                "authorized by starting an investigation."
            )

            confirmed = st.checkbox(
                "I want to start a new AI investigation.",
                key=(
                    f"confirm_investigation_"
                    f"{client_id}_{selected_code}"
                ),
            )

            if st.button(
                "Start AI investigation",
                type="primary",
                use_container_width=True,
                disabled=(
                    not confirmed
                    or bool(unresolved)
                ),
                key=f"start_investigation_{client_id}",
            ):

                try:

                    with st.spinner(
                        "Running specialized AI agents. "
                        "Please wait for the workflow result..."
                    ):

                        result = api.start_workflow(
                            client_id,
                            selected_code,
                        )

                    st.session_state[workflow_key] = (
                        result["workflow_id"]
                    )

                    st.rerun()

                except DashboardAPIError as exc:

                    handle_api_error(exc)

                    st.warning(
                        "Refresh investigation history "
                        "before attempting another request."
                    )

                    return

    st.markdown("#### Previous investigations")

    st.button(
        "Refresh investigations",
        key=f"refresh_investigations_{client_id}",
    )

    if not workflows:

        st.info(
            "No previous investigations are available."
        )

        return

    st.caption(
        "Showing up to 200 recent investigations "
        "for the selected client."
    )

    rows = []

    for item in workflows:

        rows.append({
            "Requisition": item["requisition_code"],
            "Status": format_label(
                item["workflow_status"]
            ),
            "Trigger": format_label(
                item["trigger_type"]
            ),
            "Bottlenecks": item["bottleneck_count"],
            "Recommendations": item["recommendation_count"],
            "Approval": format_label(
                item["approval_status"]
            ),
            "Started": format_datetime(
                item.get("started_at"),
                client["timezone"],
            ),
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True,
    )

    workflows_by_id = {
        item["workflow_id"]: item
        for item in workflows
    }

    if (
        st.session_state.get(workflow_key)
        not in workflows_by_id
    ):

        st.session_state.pop(workflow_key, None)

    selected_workflow = st.selectbox(
        "Select investigation to review",
        options=list(workflows_by_id),
        format_func=lambda workflow_id: (
            f"{workflows_by_id[workflow_id]['requisition_code']} | "
            f"{format_label(workflows_by_id[workflow_id]['workflow_status'])} | "
            f"{format_datetime(workflows_by_id[workflow_id].get('started_at'), client['timezone'])}"
        ),
        key=workflow_key,
    )

    try:

        result = api.get_workflow(
            client_id,
            selected_workflow,
        )

    except DashboardAPIError as exc:

        handle_api_error(exc)

        return

    render_investigation_result(
        result,
        client,
    )