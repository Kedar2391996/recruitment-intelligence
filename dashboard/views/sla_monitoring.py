import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.api_client import (
    DashboardAPIClient,
    DashboardAPIError,
)

from dashboard.authentication import handle_api_error

from dashboard.views.requisitions import (
    format_label,
    open_investigation,
)


SEVERITY_COLORS = {
    "Critical": "#DC2626",
    "High": "#D97706",
    "Medium": "#EAB308",
    "Low": "#64748B",
}


def format_responsible_party(item):

    party = format_label(
        item["responsible_party"]
    )

    if item.get("responsible_supplier_id") is not None:

        return (
            f"{party} "
            f"(Supplier ID: "
            f"{item['responsible_supplier_id']})"
        )

    if item.get("responsible_user_id") is not None:

        return (
            f"{party} "
            f"(User ID: "
            f"{item['responsible_user_id']})"
        )

    return party


def render_severity_chart(result):

    chart_data = pd.DataFrame([
        {
            "Severity": severity,
            "Count": result[f"{severity.lower()}_count"],
        }
        for severity in SEVERITY_COLORS
    ])

    chart_data = chart_data[
        chart_data["Count"] > 0
    ]

    if chart_data.empty:

        st.info("No active bottlenecks detected.")

        return

    fig = px.pie(
        chart_data,
        names="Severity",
        values="Count",
        hole=0.65,
        color="Severity",
        color_discrete_map=SEVERITY_COLORS,
    )

    fig.update_traces(
        textinfo="percent+value"
    )

    fig.update_layout(
        height=300,
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(
            orientation="h",
            y=-0.1,
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )


def render_bottleneck_details(item, client_id):

    severity = item["severity"]

    st.subheader(
        format_label(item["bottleneck_type"])
    )

    st.caption(
        f"{item['requisition_code']} | "
        f"{format_label(item['monitoring_type'])}"
    )

    message = (
        f"{format_label(severity)} severity — "
        f"{item['description']}"
    )

    if severity == "CRITICAL":

        st.error(message)

    elif severity == "HIGH":

        st.warning(message)

    else:

        st.info(message)

    st.write(
        "**Responsible party:**",
        format_responsible_party(item),
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Affected activities",
        item["affected_count"],
    )

    c2.metric(
        "Breached activities",
        item["breached_count"],
    )

    c3.metric(
        "At-risk activities",
        item["at_risk_count"],
    )

    c4, c5 = st.columns(2)

    has_sla_evidence = any(
        "sla_status" in evidence
        for evidence in item["evidence"]
    )

    if has_sla_evidence:

        c4.metric(
            "Maximum overdue business hours",
            f"{item['max_overdue_minutes'] / 60:.2f}",
        )

        c5.metric(
            "Maximum SLA utilization",
            f"{item['max_utilization_percentage']:.1f}%",
        )

    else:

        c4.metric(
            "Overdue business hours",
            "N/A",
        )

        c5.metric(
            "SLA utilization",
            "N/A",
        )

        st.caption(
            "This is an operational bottleneck, "
            "not a directly timed SLA activity."
        )

    st.markdown("#### Supporting evidence")

    if not item["evidence"]:

        st.info("No additional evidence is available.")

    for index, evidence in enumerate(
        item["evidence"],
        start=1,
    ):

        with st.expander(f"Evidence {index}"):

            st.json(evidence, expanded=True)

    st.caption(
        f"Bottleneck reference: {item['bottleneck_key']}"
    )

    st.button(
        "Open AI investigation",
        type="primary",
        use_container_width=True,
        key=f"sla_investigate_{client_id}",
        on_click=open_investigation,
        args=(
            client_id,
            item["requisition_code"],
        ),
    )


def render_sla_monitoring(
    api: DashboardAPIClient,
    client: dict,
):

    client_id = client["client_id"]

    header, refresh = st.columns([5, 1])

    with header:

        st.title("Live SLA monitoring")

        st.caption(
            "Identify SLA breaches, emerging risks "
            "and operational recruitment bottlenecks."
        )

    with refresh:

        st.button(
            "Refresh",
            key=f"refresh_sla_{client_id}",
            use_container_width=True,
        )

    try:

        with st.spinner("Evaluating current recruitment SLAs..."):

            result = api.get_client_bottlenecks(
                client_id
            )

    except DashboardAPIError as exc:

        handle_api_error(exc)

        return

    evaluated_at = (
        pd.to_datetime(
            result["evaluated_at"],
            utc=True,
        )
        .tz_convert(client["timezone"])
        .strftime("%d %b %Y, %I:%M:%S %p")
    )

    st.caption(
        f"Last evaluated: {evaluated_at} "
        f"({client['timezone']})"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total bottlenecks",
        result["bottleneck_count"],
    )

    c2.metric(
        "Critical",
        result["critical_count"],
    )

    c3.metric(
        "High severity",
        result["high_count"],
    )

    c4.metric(
        "Affected requisitions",
        result["affected_requisition_count"],
    )

    c5, c6, c7, c8 = st.columns(4)

    c5.metric(
        "Reactive bottlenecks",
        result["reactive_count"],
    )

    c6.metric(
        "Proactive bottlenecks",
        result["proactive_count"],
    )

    c7.metric(
        "Breached activities",
        result["breached_activity_count"],
    )

    c8.metric(
        "At-risk activities",
        result["at_risk_activity_count"],
    )

    bottlenecks = result["bottlenecks"]

    if not bottlenecks:

        st.success(
            "No recruitment bottlenecks currently "
            "require attention."
        )

        return

    chart_col, summary_col = st.columns([3, 2])

    with chart_col:

        with st.container(border=True):

            st.markdown("#### Severity distribution")

            render_severity_chart(result)

    with summary_col:

        with st.container(border=True):

            st.markdown("#### Monitoring intelligence")

            st.write(
                "**Reactive monitoring:**",
                "Existing SLA breaches and operational issues.",
            )

            st.write(
                "**Proactive monitoring:**",
                "Activities approaching their SLA deadlines.",
            )

            st.divider()

            st.caption(
                "SLA calculations use configured client "
                "business hours, holidays and hold periods."
            )

            st.caption(
                "Monitoring results are calculated "
                "from current recruitment data, "
                "not historical AI findings."
            )

    st.markdown("#### Bottleneck register")

    f1, f2, f3 = st.columns(3)

    with f1:

        requisition_options = ["ALL"] + sorted({
            item["requisition_code"]
            for item in bottlenecks
        })

        requisition = st.selectbox(
            "Requisition",
            options=requisition_options,
            format_func=lambda value: (
                "All requisitions"
                if value == "ALL"
                else value
            ),
            key=f"sla_req_{client_id}",
        )

    with f2:

        severity = st.selectbox(
            "Severity",
            options=[
                "ALL",
                "CRITICAL",
                "HIGH",
                "MEDIUM",
                "LOW",
            ],
            format_func=format_label,
            key=f"sla_severity_{client_id}",
        )

    with f3:

        monitoring_type = st.selectbox(
            "Monitoring type",
            options=[
                "ALL",
                "REACTIVE",
                "PROACTIVE",
            ],
            format_func=format_label,
            key=f"sla_type_{client_id}",
        )

    filtered = [

        item

        for item in bottlenecks

        if (
            requisition == "ALL"
            or item["requisition_code"] == requisition
        )

        and (
            severity == "ALL"
            or item["severity"] == severity
        )

        and (
            monitoring_type == "ALL"
            or item["monitoring_type"] == monitoring_type
        )
    ]

    st.caption(
        f"Showing {len(filtered)} of "
        f"{len(bottlenecks)} bottlenecks."
    )

    if not filtered:

        st.info(
            "No bottlenecks match the selected filters."
        )

        return

    rows = []

    for item in filtered:

        has_sla_evidence = any(
            "sla_status" in evidence
            for evidence in item["evidence"]
        )

        rows.append({
            "Requisition": item["requisition_code"],
            "Bottleneck": format_label(item["bottleneck_type"]),
            "Severity": format_label(item["severity"]),
            "Monitoring": format_label(item["monitoring_type"]),
            "Responsible party": format_responsible_party(item),
            "Affected": item["affected_count"],
            "Breached": item["breached_count"],
            "At risk": item["at_risk_count"],
            "Overdue hours": (
                round(item["max_overdue_minutes"] / 60, 2)
                if has_sla_evidence
                else None
            ),
            "SLA utilization (%)": (
                round(item["max_utilization_percentage"], 1)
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

        return f"color: {color}; font-weight: bold"

    styled_table = table.style.map(
        severity_style,
        subset=["Severity"],
    )

    st.dataframe(
        styled_table,
        hide_index=True,
        use_container_width=True,
    )

    bottlenecks_by_key = {
        item["bottleneck_key"]: item
        for item in filtered
    }

    selection_key = f"selected_bottleneck_{client_id}"

    if (
        st.session_state.get(selection_key)
        not in bottlenecks_by_key
    ):

        st.session_state.pop(selection_key, None)

    selected_key = st.selectbox(
        "Select bottleneck to inspect",
        options=list(bottlenecks_by_key),
        format_func=lambda key: (
            f"{bottlenecks_by_key[key]['requisition_code']} | "
            f"{format_label(bottlenecks_by_key[key]['bottleneck_type'])} | "
            f"{format_responsible_party(bottlenecks_by_key[key])}"
        ),
        key=selection_key,
    )

    with st.container(border=True):

        render_bottleneck_details(
            bottlenecks_by_key[selected_key],
            client_id,
        )