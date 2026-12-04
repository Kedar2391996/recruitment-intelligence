from collections import Counter

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.api_client import (
    DashboardAPIClient,
    DashboardAPIError,
)

from dashboard.authentication import handle_api_error

from dashboard.views.requisitions import format_label

from dashboard.views.sla_monitoring import (
    format_responsible_party,
)


SEVERITY_COLORS = {
    "Critical": "#DC2626",
    "High": "#D97706",
    "Medium": "#EAB308",
    "Low": "#64748B",
}


WORKFLOW_COLORS = {
    "Completed": "#16A34A",
    "Awaiting Approval": "#D97706",
    "Failed": "#DC2626",
    "Execution Failed": "#DC2626",
    "Partially Completed": "#0D9488",
    "Running": "#2563EB",
    "Rejected": "#64748B",
    "Ready For Execution": "#2563EB",
    "Execution Review Required": "#EA580C",
    "Execution Retry Pending": "#D97706",
}


SEVERITY_ORDER = {
    "CRITICAL": 0,
    "HIGH": 1,
    "MEDIUM": 2,
    "LOW": 3,
}


def navigate_to(page):

    st.session_state["selected_page"] = page


def format_datetime(value, timezone):

    if not value:

        return "Not available"

    timestamp = pd.to_datetime(
        value,
        utc=True,
        errors="coerce",
    )

    if pd.isna(timestamp):

        return "Not available"

    return timestamp.tz_convert(
        timezone
    ).strftime("%d %b %Y, %I:%M %p")


def apply_chart_layout(fig, height=250):

    fig.update_layout(
        height=height,
        margin=dict(
            l=10,
            r=15,
            t=10,
            b=10,
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial",
            size=12,
            color="#475569",
        ),
    )

    return fig


# ==============================================
# Operational KPI cards
# ==============================================


def render_operational_metrics(
    requisitions,
    monitoring,
    workflows,
):

    awaiting_approval = sum(
        item["workflow_status"] == "AWAITING_APPROVAL"
        for item in workflows
    )

    st.markdown("### Recruitment operations")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Open requisitions",
        requisitions["open_requisition_count"],
    )

    c2.metric(
        "Open positions",
        requisitions["open_position_count"],
    )

    c3.metric(
        "Active bottlenecks",
        monitoring["bottleneck_count"],
    )

    c4.metric(
        "Awaiting approval",
        awaiting_approval,
    )

    st.caption(
        f"Total requisitions: "
        f"{requisitions['requisition_count']} | "
        f"On hold: "
        f"{requisitions['on_hold_requisition_count']}"
    )


# ==============================================
# SLA health metrics
# ==============================================


def render_sla_metrics(monitoring):

    st.markdown("### SLA health")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Critical bottlenecks",
        monitoring["critical_count"],
    )

    c2.metric(
        "Breached activities",
        monitoring["breached_activity_count"],
    )

    c3.metric(
        "At-risk activities",
        monitoring["at_risk_activity_count"],
    )

    c4.metric(
        "Affected requisitions",
        monitoring["affected_requisition_count"],
    )

    if monitoring["critical_count"] > 0:

        st.warning(
            f"{monitoring['critical_count']} critical "
            "bottleneck(s) require immediate attention."
        )

    elif monitoring["bottleneck_count"] == 0:

        st.success(
            "No active recruitment bottlenecks detected."
        )

    else:

        st.info(
            "Active recruitment bottlenecks "
            "require monitoring."
        )


# ==============================================
# Bottleneck severity chart
# ==============================================


def render_severity_chart(monitoring):

    chart_data = pd.DataFrame([
        {
            "Severity": severity,
            "Count": monitoring[
                f"{severity.lower()}_count"
            ],
        }
        for severity in SEVERITY_COLORS
    ])

    if monitoring["bottleneck_count"] == 0:

        st.info("No active bottlenecks.")

        return

    fig = px.bar(
        chart_data,
        x="Count",
        y="Severity",
        color="Severity",
        orientation="h",
        text="Count",
        color_discrete_map=SEVERITY_COLORS,
        category_orders={
            "Severity": list(SEVERITY_COLORS)
        },
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title=None,
        yaxis_title=None,
        bargap=0.45,
    )

    fig.update_xaxes(
        showgrid=False,
        rangemode="tozero",
        dtick=1,
    )


    fig.update_yaxes(
        categoryorder="array",
        categoryarray=[
            "Critical",
            "High",
            "Medium",
            "Low",
        ],
        autorange="reversed",
    )


    apply_chart_layout(fig)

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": False,
        },
    )

    c1, c2 = st.columns(2)

    c1.caption(
        f"Reactive: {monitoring['reactive_count']}"
    )

    c2.caption(
        f"Proactive: {monitoring['proactive_count']}"
    )


# ==============================================
# Investigation activity chart
# ==============================================


def render_workflow_chart(workflows):

    if not workflows:

        st.info(
            "No AI investigations have been started "
            "for this client."
        )

        return

    counts = Counter(
        format_label(item["workflow_status"])
        for item in workflows
    )

    chart_data = pd.DataFrame([
        {
            "Status": status,
            "Count": count,
        }
        for status, count in counts.items()
    ])

    fig = px.pie(
        chart_data,
        names="Status",
        values="Count",
        hole=0.72,
        color="Status",
        color_discrete_map=WORKFLOW_COLORS,
    )

    fig.update_traces(
        textinfo="percent",
        marker=dict(
            line=dict(
                color="#FFFFFF",
                width=2,
            )
        ),
    )

    fig.update_layout(
        legend=dict(
            orientation="h",
            y=-0.12,
            x=0.5,
            xanchor="center",
        ),
        annotations=[
            dict(
                text=(
                    f"<b>{len(workflows)}</b>"
                    "<br>Investigations"
                ),
                x=0.5,
                y=0.5,
                font_size=16,
                showarrow=False,
            )
        ],
    )

    apply_chart_layout(fig)

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": False,
        },
    )

    scheduled = sum(
        item["trigger_type"] == "SCHEDULED"
        for item in workflows
    )

    manual = sum(
        item["trigger_type"] == "MANUAL"
        for item in workflows
    )

    c1, c2 = st.columns(2)

    c1.caption(f"Manual: {manual}")
    c2.caption(f"Scheduled: {scheduled}")


# ==============================================
# Combined intelligence charts
# ==============================================


def render_intelligence_charts(
    monitoring,
    workflows,
    client_id,
):

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.markdown("#### Bottleneck severity")

            render_severity_chart(monitoring)

            st.button(
                "View SLA monitoring",
                key=f"overview_sla_{client_id}",
                use_container_width=True,
                on_click=navigate_to,
                args=("SLA Monitoring",),
            )

    with right:

        with st.container(border=True):

            st.markdown("#### AI investigation activity")

            render_workflow_chart(workflows)

            st.button(
                "View AI investigations",
                key=f"overview_ai_{client_id}",
                use_container_width=True,
                on_click=navigate_to,
                args=("AI Investigations",),
            )


# ==============================================
# Priority bottlenecks
# ==============================================


def render_priority_bottlenecks(
    monitoring,
    client_id,
):

    st.markdown("### Priority bottlenecks")

    bottlenecks = monitoring["bottlenecks"]

    if not bottlenecks:

        st.success(
            "No bottlenecks currently require attention."
        )

        return

    ordered = sorted(
        bottlenecks,
        key=lambda item: (
            SEVERITY_ORDER.get(
                item["severity"],
                99,
            ),
            -item["max_overdue_minutes"],
            -item["affected_count"],
        ),
    )

    rows = []

    for item in ordered[:5]:

        has_sla_evidence = any(
            "sla_status" in evidence
            for evidence in item["evidence"]
        )

        rows.append({
            "Requisition": item["requisition_code"],
            "Bottleneck": format_label(
                item["bottleneck_type"]
            ),
            "Severity": format_label(
                item["severity"]
            ),
            "Monitoring": format_label(
                item["monitoring_type"]
            ),
            "Responsible party": (
                format_responsible_party(item)
            ),
            "Overdue hours": (
                round(
                    item["max_overdue_minutes"] / 60,
                    2,
                )
                if has_sla_evidence
                else None
            ),
        })

    table = pd.DataFrame(rows)

    def severity_style(value):

        color = SEVERITY_COLORS.get(
            value,
            "#64748B",
        )

        return (
            f"color: {color}; "
            "font-weight: bold;"
        )

    styled_table = table.style.map(
        severity_style,
        subset=["Severity"],
    )

    st.dataframe(
        styled_table,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Overdue hours": st.column_config.NumberColumn(
                format="%.2f"
            )
        },
    )

    st.caption(
        f"Showing the top {len(rows)} of "
        f"{len(bottlenecks)} active bottlenecks, "
        "prioritized by severity and overdue duration."
    )


# ==============================================
# Recent AI investigations
# ==============================================


def render_recent_investigations(
    workflows,
    client,
):

    st.markdown("### Recent AI investigations")

    if not workflows:

        st.info(
            "No investigation history is available."
        )

        return

    rows = []

    for item in workflows[:5]:

        rows.append({
            "Requisition": item["requisition_code"],
            "Trigger": format_label(
                item["trigger_type"]
            ),
            "Status": format_label(
                item["workflow_status"]
            ),
            "Bottlenecks": item["bottleneck_count"],
            "Recommendations": (
                item["recommendation_count"]
            ),
            "Started": format_datetime(
                item.get("started_at"),
                client["timezone"],
            ),
        })

    table = pd.DataFrame(rows)

    def status_style(value):

        color = WORKFLOW_COLORS.get(
            value,
            "#64748B",
        )

        return (
            f"color: {color}; "
            "font-weight: bold;"
        )

    styled_table = table.style.map(
        status_style,
        subset=["Status"],
    )

    st.dataframe(
        styled_table,
        hide_index=True,
        use_container_width=True,
    )

    st.caption(
        "Investigation metrics reflect up to "
        "200 recent stored workflows. "
        "Historical findings may differ from "
        "current SLA monitoring results."
    )


# ==============================================
# Investigation performance
# ==============================================


def render_investigation_performance(
    workflows,
    client,
):

    st.markdown("### Investigation performance")

    completed = sum(
        item["workflow_status"] == "COMPLETED"
        for item in workflows
    )

    failed = sum(
        item["workflow_status"] in {
            "FAILED",
            "EXECUTION_FAILED",
        }
        for item in workflows
    )

    awaiting_approval = sum(
        item["workflow_status"] == "AWAITING_APPROVAL"
        for item in workflows
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Recent investigations",
        len(workflows),
    )

    c2.metric(
        "Completed",
        completed,
    )

    c3.metric(
        "Awaiting approval",
        awaiting_approval,
    )

    c4.metric(
        "Failed",
        failed,
    )

    if awaiting_approval > 0:

        if client["can_approve"]:

            st.button(
                "Review pending approvals",
                type="primary",
                key=(
                    f"overview_approvals_"
                    f"{client['client_id']}"
                ),
                on_click=navigate_to,
                args=("Approval Center",),
            )

        else:

            st.info(
                "Pending corrective actions require "
                "approval from an authorized "
                "MSP Operations Manager."
            )


# ==============================================
# Workspace information
# ==============================================


def render_workspace_information(client):

    with st.expander("Client workspace information"):

        c1, c2 = st.columns(2)

        with c1:

            st.write(
                "**Client:**",
                client["client_name"],
            )

            st.write(
                "**Client code:**",
                client["client_code"],
            )

            st.write(
                "**Timezone:**",
                client["timezone"],
            )

        with c2:

            st.write(
                "**Assigned roles:**",
                ", ".join(
                    format_label(role)
                    for role in client["roles"]
                ),
            )

            st.write(
                "**Approval permission:**",
                "Authorized"
                if client["can_approve"]
                else "Not authorized",
            )

        st.caption(
            "SLA monitoring uses client-specific "
            "business hours, holidays and SLA policies."
        )


# ==============================================
# Main overview page
# ==============================================


def render_overview(
    api: DashboardAPIClient,
    client: dict,
):

    client_id = client["client_id"]

    header, refresh = st.columns([5, 1])

    with header:

        st.title("Recruitment command center")

        st.caption(
            f"{client['client_name']} | "
            "Workforce operations and AI intelligence"
        )

    with refresh:

        st.button(
            "Refresh dashboard",
            key=f"refresh_overview_{client_id}",
            use_container_width=True,
        )

    try:

        with st.spinner(
            "Loading recruitment intelligence..."
        ):

            requisitions = api.list_requisitions(
                client_id
            )

            monitoring = api.get_client_bottlenecks(
                client_id
            )

            workflow_result = api.list_workflows(
                client_id=client_id,
                limit=200,
            )

    except DashboardAPIError as exc:

        handle_api_error(exc)

        return

    workflows = workflow_result["workflows"]

    evaluated_at = format_datetime(
        monitoring["evaluated_at"],
        client["timezone"],
    )

    st.caption(
        f"SLA last evaluated: {evaluated_at} "
        f"({client['timezone']})"
    )

    render_operational_metrics(
        requisitions,
        monitoring,
        workflows,
    )

    render_sla_metrics(monitoring)

    render_intelligence_charts(
        monitoring,
        workflows,
        client_id,
    )

    render_priority_bottlenecks(
        monitoring,
        client_id,
    )

    render_recent_investigations(
        workflows,
        client,
    )

    render_investigation_performance(
        workflows,
        client,
    )

    render_workspace_information(client)
