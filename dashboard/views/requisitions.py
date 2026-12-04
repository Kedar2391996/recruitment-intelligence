import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.api_client import (
    DashboardAPIClient,
    DashboardAPIError,
)

from dashboard.authentication import handle_api_error


def format_label(value):

    return str(value).replace("_", " ").title()


def open_investigation(client_id, requisition_code):

    st.session_state["investigation_client_id"] = client_id

    st.session_state["investigation_requisition_code"] = (
        requisition_code
    )

    st.session_state["selected_page"] = "AI Investigations"


def render_job_details(req, client):

    positions = req["positions"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total positions", positions["total"])
    c2.metric("Open positions", positions["open"])
    c3.metric("Filled positions", positions["filled"])
    c4.metric("Cancelled positions", positions["cancelled"])

    left, right = st.columns(2)

    with left:

        st.markdown("#### Job information")

        st.write("**Specialization:**", req["specialization_name"])

        st.write("**Priority:**", format_label(req["priority"]))

        st.write(
            "**Status:**",
            format_label(req["requisition_status"]),
        )

        st.write("**Work mode:**", format_label(req["work_mode"]))

        location = ", ".join(
            value
            for value in [
                req.get("work_city"),
                req.get("work_state"),
            ]
            if value
        )

        st.write("**Location:**", location or "Not specified")

        minimum = req["min_experience_years"]
        maximum = req.get("max_experience_years")

        experience = (
            f"{minimum:g} - {maximum:g} years"
            if maximum is not None
            else f"{minimum:g}+ years"
        )

        st.write("**Experience:**", experience)

    with right:

        st.markdown("#### Assignment and timeline")

        st.write(
            "**Hiring manager ID:**",
            req["hiring_manager_id"],
        )

        st.write(
            "**MSP recruiter ID:**",
            req.get("msp_recruiter_id") or "Unassigned",
        )

        st.write("**Start date:**", req["start_date"])
        st.write("**End date:**", req["end_date"])

        for label, field in [
            ("Released at", "released_at"),
            ("Assigned at", "assigned_at"),
        ]:

            value = req.get(field)

            if value:

                value = (
                    pd.to_datetime(value, utc=True)
                    .tz_convert(client["timezone"])
                    .strftime("%d %b %Y, %I:%M %p")
                )

            st.write(f"**{label}:**", value or "Not available")

    st.divider()

    st.markdown("#### Job description")

    st.write(req["job_description"])

    st.markdown("#### Required skills")

    st.write(req["required_skills"])

    st.markdown("#### Preferred skills")

    st.write(
        req.get("preferred_skills") or "Not specified"
    )

    st.markdown("#### Required qualification")

    st.write(
        req.get("required_qualification") or "Not specified"
    )


def render_candidate_pipeline(api, client_id, code):

    result = api.get_candidate_pipeline(
        client_id=client_id,
        requisition_code=code,
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total candidates", result["total_bids"])

    c2.metric(
        "MSP screening",
        result["pending_msp_screening"],
    )

    c3.metric(
        "HM review",
        result["pending_hm_review"],
    )

    c4.metric(
        "Interviews in progress",
        result["interview_in_progress"],
    )

    c5, c6, c7, c8 = st.columns(4)

    c5.metric(
        "Pending interview",
        result["pending_interview"],
    )

    c6.metric("Selected", result["selected"])

    c7.metric("Rejected", result["rejected"])

    c8.metric(
        "Withdrawn / Cancelled",
        result["withdrawn"] + result["cancelled"],
    )

    breakdown = result["status_breakdown"]

    if not breakdown:

        st.info("No candidates have been submitted.")

        return

    chart_data = pd.DataFrame([
        {
            "Stage": format_label(status),
            "Candidates": count,
        }
        for status, count in breakdown.items()
    ])

    fig = px.bar(
        chart_data,
        x="Candidates",
        y="Stage",
        orientation="h",
        text="Candidates",
        color_discrete_sequence=["#2563EB"],
    )

    fig.update_layout(
        height=350,
        margin=dict(l=10, r=10, t=15, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )


def render_eligible_suppliers(api, client_id, code):

    result = api.get_eligible_suppliers(
        client_id=client_id,
        requisition_code=code,
    )

    st.metric(
        "Additional eligible suppliers",
        result["eligible_supplier_count"],
    )

    st.caption(
        "These suppliers match the requisition "
        "specialization and have not already "
        "received this requisition."
    )

    st.info(result["message"])

    suppliers = result["eligible_suppliers"]

    if not suppliers:

        return

    table = pd.DataFrame([
        {
            "Supplier code": item["supplier_code"],
            "Supplier name": item["supplier_name"],
            "Supplier ID": item["supplier_id"],
        }
        for item in suppliers
    ])

    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True,
    )

    st.caption(
        "Eligibility does not guarantee current "
        "candidate availability. AI investigation "
        "performs additional supplier analysis."
    )


def render_interviews(api, client_id, code):

    result = api.get_interviews(
        client_id=client_id,
        requisition_code=code,
    )

    st.metric(
        "Recorded interviews",
        result["interview_count"],
    )

    interviews = result["interviews"]

    if not interviews:

        st.info("No interview records are available.")

        return

    for index, interview in enumerate(interviews, start=1):

        label = interview.get(
            "interview_code",
            f"Interview {index}",
        )

        status = interview.get("interview_status")

        if status:

            label = f"{label} — {format_label(status)}"

        with st.expander(str(label)):

            st.json(interview, expanded=False)


def render_requisitions(
    api: DashboardAPIClient,
    client: dict,
):

    client_id = client["client_id"]

    header, refresh = st.columns([5, 1])

    with header:

        st.title("Recruitment requisitions")

        st.caption(
            "Monitor workforce demand, candidate "
            "progress and recruitment assignments."
        )

    with refresh:

        st.button(
            "Refresh",
            key=f"refresh_requisitions_{client_id}",
            use_container_width=True,
        )

    try:

        result = api.list_requisitions(client_id)

    except DashboardAPIError as exc:

        handle_api_error(exc)

        return

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total requisitions",
        result["requisition_count"],
    )

    c2.metric(
        "Open requisitions",
        result["open_requisition_count"],
    )

    c3.metric(
        "On hold",
        result["on_hold_requisition_count"],
    )

    c4.metric(
        "Open positions",
        result["open_position_count"],
    )

    requisitions = result["requisitions"]

    if not requisitions:

        st.info("No requisitions are available.")

        return

    st.markdown("#### Requisition register")

    search_col, status_col = st.columns([2, 1])

    with search_col:

        search = st.text_input(
            "Search requisitions",
            placeholder="Requisition code or job title",
            key=f"req_search_{client_id}",
        ).strip().lower()

    with status_col:

        statuses = ["ALL"] + sorted({
            item["requisition_status"]
            for item in requisitions
        })

        status = st.selectbox(
            "Requisition status",
            options=statuses,
            format_func=format_label,
            key=f"req_status_{client_id}",
        )

    filtered = [

        item

        for item in requisitions

        if (
            status == "ALL"
            or item["requisition_status"] == status
        )

        and (
            not search
            or search in item["requisition_code"].lower()
            or search in item["job_title"].lower()
        )
    ]

    st.caption(
        f"Showing {len(filtered)} of "
        f"{len(requisitions)} requisitions."
    )

    if not filtered:

        st.info("No requisitions match the selected filters.")

        return

    table = pd.DataFrame([
        {
            "Requisition": item["requisition_code"],
            "Job title": item["job_title"],
            "Specialization": item["specialization_name"],
            "Priority": format_label(item["priority"]),
            "Status": format_label(item["requisition_status"]),
            "Positions": item["positions"]["total"],
            "Open": item["positions"]["open"],
            "Filled": item["positions"]["filled"],
        }
        for item in filtered
    ])

    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True,
    )

    requisitions_by_code = {
        item["requisition_code"]: item
        for item in filtered
    }

    selection_key = f"selected_requisition_{client_id}"

    if (
        st.session_state.get(selection_key)
        not in requisitions_by_code
    ):

        st.session_state.pop(selection_key, None)

    selected_code = st.selectbox(
        "Select requisition to inspect",
        options=list(requisitions_by_code),
        format_func=lambda code: (
            f"{code} — "
            f"{requisitions_by_code[code]['job_title']}"
        ),
        key=selection_key,
    )

    req = requisitions_by_code[selected_code]

    st.divider()

    title_col, action_col = st.columns([3, 2])

    with title_col:

        st.subheader(req["job_title"])

        st.caption(
            f"{selected_code} | "
            f"{format_label(req['requisition_status'])}"
        )

    with action_col:

        st.button(
            "Open AI investigation",
            type="primary",
            use_container_width=True,
            key=f"req_investigate_{client_id}_{selected_code}",
            disabled=req["requisition_status"] != "OPEN",
            on_click=open_investigation,
            args=(client_id, selected_code),
        )

    section = st.radio(
        "Requisition details",
        options=[
            "Job details",
            "Candidate pipeline",
            "Eligible suppliers",
            "Interview history",
        ],
        horizontal=True,
        key=f"req_section_{client_id}",
    )

    with st.container(border=True):

        try:

            if section == "Job details":

                render_job_details(req, client)

            elif section == "Candidate pipeline":

                render_candidate_pipeline(
                    api, client_id, selected_code
                )

            elif section == "Eligible suppliers":

                render_eligible_suppliers(
                    api, client_id, selected_code
                )

            elif section == "Interview history":

                render_interviews(
                    api, client_id, selected_code
                )

        except DashboardAPIError as exc:

            handle_api_error(exc)