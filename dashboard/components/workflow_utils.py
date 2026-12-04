from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st


def format_status(value):

    if value is None:
        return "—"

    return str(value).replace("_", " ").title()


def format_timestamp(value, timezone="Asia/Kolkata"):

    if not value:
        return "—"

    try:

        timestamp = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        return timestamp.astimezone(
            ZoneInfo(timezone)
        ).strftime("%d %b %Y, %I:%M:%S %p")

    except (ValueError, TypeError, KeyError):

        return str(value)


def render_table(rows):

    if not rows:

        st.info("No records available.")
        return

    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True,
    )


def select_workflow(workflows, client, prefix):

    if not workflows:

        st.info("No matching workflows available.")
        return None

    workflows_by_id = {
        item["workflow_id"]: item
        for item in workflows
    }

    timezone = client.get(
        "timezone",
        "Asia/Kolkata",
    )

    def workflow_label(workflow_id):

        item = workflows_by_id[workflow_id]

        return (
            f"{item['requisition_code']} | "
            f"{format_status(item['workflow_status'])} | "
            f"{format_timestamp(item.get('started_at'), timezone)}"
        )

    selected_id = st.selectbox(
        "Select workflow",
        options=list(workflows_by_id),
        format_func=workflow_label,
        key=f"{prefix}_workflow_{client['client_id']}",
    )

    return workflows_by_id[selected_id]