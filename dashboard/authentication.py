
import streamlit as st

from dashboard.api_client import (
    DashboardAPIClient,
    DashboardAPIError,
)


def is_authenticated() -> bool:

    return bool(
        st.session_state.get("access_token")
        and st.session_state.get("user_profile")
    )


def logout():

    for key in list(st.session_state.keys()):

        del st.session_state[key]

    st.rerun()


def get_api_client() -> DashboardAPIClient:

    return DashboardAPIClient(
        token=st.session_state["access_token"]
    )


def handle_api_error(error: DashboardAPIError):

    if error.status_code == 401:

        logout()

    st.error(str(error))


def render_login():

    left, center, right = st.columns(
        [1, 2, 1]
    )

    with center:

        st.markdown(
            """
            <div class="login-brand">
                <div class="brand-icon">T</div>
                <h1>TalentIQ</h1>
                <p>
                    Recruitment Bottleneck Intelligence
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.container(border=True):

            st.subheader("Welcome to TalentIQ")

            st.caption(
                "Sign in to your recruitment "
                "intelligence workspace."
            )

            with st.form(
                "login_form",
                clear_on_submit=True,
            ):

                token = st.text_input(
                    "Access token",
                    type="password",
                    placeholder="Enter your access token",
                )

                submitted = st.form_submit_button(
                    "Sign in to workspace",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:

                if not token.strip():

                    st.warning(
                        "Please enter your access token."
                    )

                    return

                try:

                    with st.spinner(
                        "Authenticating..."
                    ):

                        api = DashboardAPIClient(
                            token=token
                        )

                        profile = api.get_profile()

                        assignments = (
                            api.get_authorized_clients()
                        )

                    clients = assignments.get(
                        "clients",
                        [],
                    )

                    if not clients:

                        st.error(
                            "No authorized clients "
                            "are assigned to your account."
                        )

                        return

                    st.session_state[
                        "access_token"
                    ] = token.strip()

                    st.session_state[
                        "user_profile"
                    ] = profile

                    st.session_state[
                        "authorized_clients"
                    ] = clients

                    st.rerun()

                except DashboardAPIError as exc:

                    st.error(str(exc))

        st.caption(
            "Role-based access | Client isolation "
            "| Human-controlled AI actions"
        )
