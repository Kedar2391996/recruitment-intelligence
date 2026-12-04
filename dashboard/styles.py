import streamlit as st


def apply_styles():

    st.markdown(
        """
        <style>

        /* =====================================
           TALENTIQ DESIGN SYSTEM
        ===================================== */

        :root {
            --tiq-navy: #14243B;
            --tiq-primary: #2563EB;
            --tiq-background: #F3F6FA;
            --tiq-surface: #FFFFFF;
            --tiq-text: #192B43;
            --tiq-muted: #64748B;
            --tiq-border: #E2E8F0;
        }

        /* Main application */

        .stApp {
            background-color: var(--tiq-background);
        }

        .block-container {
            padding-top: 4.5rem;
            padding-bottom: 2rem;
            padding-left: 2rem;
            padding-right: 2rem;
            max-width: 1600px;
        }

        [data-testid="stMainBlockContainer"]
        [data-testid="stVerticalBlock"] {
            gap: 0.85rem;
        }

        /* Typography */

        h1, h2, h3, h4 {
            color: var(--tiq-navy);
            letter-spacing: -0.4px;
        }

        h1 {
            font-size: 2rem !important;
            font-weight: 750 !important;
            padding-top: 0.2rem !important;
            padding-bottom: 0.35rem !important;
        }

        h2 {
            font-size: 1.5rem !important;
            font-weight: 700 !important;
        }

        h3 {
            font-size: 1.15rem !important;
            font-weight: 650 !important;
        }

        h4 {
            font-size: 1rem !important;
            font-weight: 650 !important;
        }

        /* Streamlit toolbar */

        [data-testid="stAppDeployButton"],
        .stAppDeployButton {
            display: none !important;
        }

        [data-testid="stHeader"] {
            background-color: var(--tiq-background);
        }

        footer {
            display: none;
        }

        /* =====================================
           SIDEBAR
        ===================================== */

        section[data-testid="stSidebar"] {
            background-color: var(--tiq-navy);
        }

        [data-testid="stSidebarUserContent"] {
            padding-top: 1.25rem;
            padding-bottom: 1rem;
        }

        section[data-testid="stSidebar"]
        [data-testid="stVerticalBlock"] {
            gap: 0.5rem;
        }

        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] h4,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label {
            color: #E2E8F0;
        }

        /* Sidebar brand */

        .sidebar-brand {
            color: #FFFFFF;
            font-size: 30px;
            font-weight: 800;
            letter-spacing: -1.2px;
            line-height: 1.2;
            margin-bottom: 4px;
        }

        .sidebar-tagline {
            color: #94A9C5;
            font-size: 10px;
            font-weight: 500;
            letter-spacing: 1px;
            margin-bottom: 14px;
        }

        .sidebar-section-label {
            color: #94A9C5;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.3px;
            margin-top: 12px;
            margin-bottom: 4px;
        }

        /* Client selector */

        section[data-testid="stSidebar"]
        [data-baseweb="select"] > div {
            background-color: #243B55;
            border-color: #40546E;
            border-radius: 8px;
            color: #FFFFFF;
        }

        section[data-testid="stSidebar"]
        [data-baseweb="select"] svg {
            color: #CBD5E1;
            fill: #CBD5E1;
        }

        /* Navigation */

        section[data-testid="stSidebar"]
        [role="radiogroup"] {
            gap: 3px;
        }

        section[data-testid="stSidebar"]
        [role="radiogroup"] label {
            padding: 9px 12px;
            border-radius: 7px;
            margin: 0;
            width: 100%;
            min-height: 38px;
            cursor: pointer;
            transition: background-color 0.15s ease;
        }

        section[data-testid="stSidebar"]
        [role="radiogroup"] label:hover {
            background-color: #243B55;
        }

        section[data-testid="stSidebar"]
        [role="radiogroup"] label:has(
            input:checked
        ) {
            background-color: #2563EB;
        }

        section[data-testid="stSidebar"]
        [role="radiogroup"] label:has(
            input:checked
        ) p {
            color: #FFFFFF !important;
            font-weight: 600;
        }

        section[data-testid="stSidebar"]
        [role="radiogroup"] label p {
            font-size: 14px;
        }

        /* Sidebar separators */

        section[data-testid="stSidebar"] hr {
            margin-top: 0.6rem;
            margin-bottom: 0.6rem;
            border-color: #334963;
        }

        /* Sign-out button */

        section[data-testid="stSidebar"]
        .stButton button {
            background-color: #243B55;
            color: #E2E8F0;
            border: 1px solid #40546E;
            min-height: 36px;
        }

        section[data-testid="stSidebar"]
        .stButton button p {
            color: #E2E8F0 !important;
        }

        section[data-testid="stSidebar"]
        .stButton button:hover {
            background-color: #334E6C;
            border-color: #94A9C5;
        }

        /* =====================================
           WORKSPACE HEADER
        ===================================== */

        .workspace-breadcrumb {
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.7px;
            color: #64748B;
            margin-bottom: 5px;
        }

        /* =====================================
           LOGIN PAGE
        ===================================== */

        .login-brand {
            text-align: center;
            padding: 20px 0 15px 0;
        }

        .login-brand h1 {
            font-size: 40px !important;
            font-weight: 800 !important;
            margin-bottom: 2px;
        }

        .login-brand p {
            color: #64748B;
            font-size: 14px;
        }

        .brand-icon {
            background-color: #14243B;
            color: #FFFFFF;
            width: 64px;
            height: 64px;
            line-height: 64px;
            font-size: 36px;
            font-weight: 800;
            border-radius: 16px;
            margin: 0 auto 12px auto;
            box-shadow:
                0 6px 16px rgba(20, 36, 59, 0.18);
        }

        /* =====================================
           METRIC CARDS
        ===================================== */

        div[data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 16px 18px;
            min-height: 100px;
            box-shadow:
                0 2px 6px rgba(15, 23, 42, 0.04);
        }

        [data-testid="stMetricLabel"] p {
            font-size: 13px;
            font-weight: 500;
            color: #64748B;
        }

        div[data-testid="stMetricValue"] {
            font-size: 28px;
            font-weight: 750;
            color: #14243B;
        }

        /* =====================================
           CONTAINERS AND FORMS
        ===================================== */

        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stVerticalBlock"][border="true"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            box-shadow:
                0 2px 6px rgba(15, 23, 42, 0.03);
        }

        [data-testid="stForm"] {
            border-radius: 10px;
            border-color: #E2E8F0;
        }

        [data-testid="stExpander"] {
            background-color: #FFFFFF;
            border-radius: 8px;
        }

        /* =====================================
           BUTTONS
        ===================================== */

        .stButton button,
        .stFormSubmitButton button {
            border-radius: 7px;
            font-weight: 600;
            min-height: 38px;
            transition: background-color 0.15s ease;
        }

        .stButton button[kind="primary"],
        .stFormSubmitButton button[kind="primary"] {
            background-color: #2563EB;
            border-color: #2563EB;
            color: #FFFFFF;
        }

        .stButton button:disabled,
        .stFormSubmitButton button:disabled {
            opacity: 0.55;
            cursor: not-allowed;
        }

        /* =====================================
           TABLES, TABS AND ALERTS
        ===================================== */

        div[data-testid="stDataFrame"] {
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            overflow: hidden;
        }

        [data-baseweb="tab-list"] {
            gap: 12px;
        }

        [data-baseweb="tab"] {
            font-size: 14px;
            font-weight: 600;
        }

        [data-testid="stAlert"] {
            border-radius: 8px;
        }

        /* Responsive layout */

        @media (max-width: 768px) {

            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
                padding-top: 4rem;
            }

            h1 {
                font-size: 1.6rem !important;
            }

            div[data-testid="stMetricValue"] {
                font-size: 24px;
            }
        }

        /* =====================================
   FINAL UI POLISH
===================================== */

/* Full-width sidebar navigation */

[data-testid="stSidebar"] [role="radiogroup"] {
    width: 100% !important;
    align-items: stretch !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    width: 100% !important;
    box-sizing: border-box;
    min-height: 34px;
    padding: 7px 12px !important;
}

/* Compact sidebar separators */

[data-testid="stSidebar"] hr {
    margin: 6px 0 !important;
}

/* White bordered containers */

[data-testid="stMain"]
[data-testid="stVerticalBlock"][style*="border"] {
    background-color: #FFFFFF;
    border-radius: 10px;
}

[data-testid="stMain"]
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #FFFFFF;
    border-radius: 10px;
}

/* Hide decorative heading anchor links */

[data-testid="stHeading"] a {
    display: none !important;
}

/* Improve table presentation */

[data-testid="stDataFrame"] {
    background-color: #FFFFFF;
}

/* Compact metric cards */

[data-testid="stMetric"] {
    min-height: 85px;
    padding: 12px 16px;
}

        </style>
        """,
        unsafe_allow_html=True,
    )