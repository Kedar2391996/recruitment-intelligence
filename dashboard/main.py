import sys

from html import escape
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:

    sys.path.insert(0, str(PROJECT_ROOT))


import streamlit as st

from dashboard.api_client import DashboardAPIError

from dashboard.authentication import (
    is_authenticated,
    render_login,
    logout,
    get_api_client,
    handle_api_error,
)

from dashboard.styles import apply_styles

from dashboard.views.overview import render_overview
from dashboard.views.requisitions import render_requisitions
from dashboard.views.sla_monitoring import render_sla_monitoring
from dashboard.views.investigations import render_investigations
from dashboard.views.approvals import render_approvals
from dashboard.views.execution_history import render_execution_history
from dashboard.views.audit_trail import render_audit_trail


st.set_page_config(
    page_title="TalentIQ | Recruitment Intelligence",
    page_icon="T",
    layout="wide",
    initial_sidebar_state="expanded",
)


ROLE_LABELS = {
    "MSP_MANAGER": "MSP Operations Manager",
    "MSP_RECRUITER": "MSP Recruiter",
}


def render_sidebar(clients):

    profile = st.session_state["user_profile"]

    clients_by_id = {
        client["client_id"]: client
        for client in clients
    }

    with st.sidebar:

        st.markdown(
            """
            <div class="sidebar-brand">
                TalentIQ
            </div>
            <div class="sidebar-tagline">
                RECRUITMENT INTELLIGENCE
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="sidebar-section-label">
                CLIENT WORKSPACE
            </div>
            """,
            unsafe_allow_html=True,
        )

        if (
            st.session_state.get("selected_client_id")
            not in clients_by_id
        ):

            st.session_state.pop(
                "selected_client_id", None
            )

        selected_client_id = st.selectbox(
            "Select client",
            options=list(clients_by_id),
            format_func=lambda client_id: (
                clients_by_id[client_id]["client_name"]
            ),
            key="selected_client_id",
            label_visibility="collapsed",
        )

        selected_client = clients_by_id[
            selected_client_id
        ]

        # Reset requisition selection when
        # switching between client workspaces.

        if (
            st.session_state.get("investigation_client_id")
            != selected_client_id
        ):

            st.session_state.pop(
                "investigation_client_id", None
            )

            st.session_state.pop(
                "investigation_requisition_code", None
            )

        st.caption(
            f"{selected_client['client_code']} | "
            f"{selected_client['timezone']}"
        )

        st.divider()

        st.markdown(
            """
            <div class="sidebar-section-label">
                NAVIGATION
            </div>
            """,
            unsafe_allow_html=True,
        )

        pages = [
            "Overview",
            "Requisitions",
            "SLA Monitoring",
            "AI Investigations",
        ]

        # Approval Center remains restricted
        # to authorized MSP Operations Managers.

        if selected_client["can_approve"]:

            pages.append("Approval Center")

        pages.extend([
            "Execution History",
            "Audit Trail",
        ])

        if (
            st.session_state.get("selected_page")
            not in pages
        ):

            st.session_state.pop(
                "selected_page", None
            )

        page = st.radio(
            "Navigation",
            options=pages,
            key="selected_page",
            label_visibility="collapsed",
        )

        st.divider()

        st.markdown(
            """
            <div class="sidebar-section-label">
                YOUR ACCOUNT
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.text(profile["full_name"])

        for role in selected_client["roles"]:

            st.caption(
                ROLE_LABELS.get(role, role)
            )

        if st.button(
            "Sign out",
            use_container_width=True,
            key="sidebar_sign_out",
        ):

            logout()

        st.caption("TalentIQ · Hackathon MVP")

    return selected_client, page


def render_workspace_header(client, page):

    client_code = escape(
        str(client["client_code"])
    )

    page_label = escape(
        str(page).upper()
    )

    st.markdown(
        f"""
        <div class="workspace-breadcrumb">
            WORKSPACE &nbsp;/&nbsp;
            {client_code} &nbsp;/&nbsp;
            {page_label}
        </div>
        """,
        unsafe_allow_html=True,
    )


def main():

    apply_styles()

    if not is_authenticated():

        render_login()
        return

    api = get_api_client()

    try:

        profile = api.get_profile()

        assignments = api.get_authorized_clients()

        clients = assignments.get("clients", [])

        st.session_state["user_profile"] = profile

        st.session_state["authorized_clients"] = clients

    except DashboardAPIError as exc:

        handle_api_error(exc)

        if st.button("Sign out"):

            logout()

        return

    if not clients:

        st.warning(
            "You do not have access to any active clients."
        )

        if st.button("Sign out"):

            logout()

        return

    client, page = render_sidebar(clients)

    render_workspace_header(
        client=client,
        page=page,
    )

    if page == "Overview":

        render_overview(
            api=api,
            client=client,
        )

    elif page == "Requisitions":

        render_requisitions(
            api=api,
            client=client,
        )

    elif page == "SLA Monitoring":

        render_sla_monitoring(
            api=api,
            client=client,
        )

    elif page == "AI Investigations":

        render_investigations(
            api=api,
            client=client,
        )

    elif page == "Approval Center":

        render_approvals(
            api=api,
            client=client,
        )

    elif page == "Execution History":

        render_execution_history(
            api=api,
            client=client,
        )

    elif page == "Audit Trail":

        render_audit_trail(
            api=api,
            client=client,
        )


if __name__ == "__main__":

    main()