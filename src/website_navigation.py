"""SmartPark AI website navigation."""

import streamlit as st
from pathlib import Path

PAGES = [
    "Overview",
    "Image Detection",
    "Admin Dashboard",
    "Driver Dashboard",
    "Video Monitoring",
    "Live CCTV Monitoring",
    "Smart Navigation",
    "Model Analytics",
    "System Testing",
    "About Project"
]

NAVIGATION_GROUPS = {
    "Parking": {
        "Driver Dashboard": "Driver Dashboard",
        "Smart Navigation": "Smart Navigation"
    },

    "Operations": {
        "Admin Dashboard": "Admin Dashboard",
        "Live CCTV Monitoring": "Live CCTV Monitoring",
        "Video Monitoring": "Video Monitoring",
        "Image Detection": "Image Detection"
    },

    "Research": {
        "Model Analytics": "Model Analytics",
        "System Testing": "System Testing",
        "Project Information": "About Project"
    }
}


def navigate(target):

    if target in PAGES:
        st.session_state["requested_page"] = target


def render_navigation(project_dir):

    if "main_navigation" not in st.session_state:
        st.session_state["main_navigation"] = "Overview"

    requested = st.session_state.pop(
        "requested_page", None
    )

    if requested in PAGES:
        st.session_state["main_navigation"] = requested

    if st.session_state["main_navigation"] not in PAGES:
        st.session_state["main_navigation"] = "Overview"

    current = st.session_state["main_navigation"]

    st.markdown("""
    <style>

    .sp-brand-name {
        font-size: 24px;
        font-weight: 750;
        color: #102D24;
        letter-spacing: -0.7px;
        line-height: 1.2;
    }

    .sp-brand-description {
        font-size: 11px;
        color: #64748B;
        margin-top: 4px;
    }

    .st-key-website_navigation {
        padding-top: 8px;
        padding-bottom: 12px;
        border-bottom: 1px solid #E2E8E5;
        margin-bottom: 24px;
    }

    .st-key-website_navigation button {
        border-radius: 5px !important;
        font-size: 14px;
        font-weight: 500;
        min-height: 42px;
        box-shadow: none;
    }

    </style>
    """, unsafe_allow_html=True)

    with st.container(key="website_navigation"):

        brand, home, parking, operations, research = (
            st.columns(
                [3.2, 1, 1.3, 1.5, 1.3],
                vertical_alignment="center"
            )
        )

        with brand:

            logo_col, text_col = st.columns(
                [1, 5],
                vertical_alignment="center"
            )

            with logo_col:

                logo = (
                    Path(project_dir)
                    / "assets/favicon.png"
                )

                if logo.exists():
                    st.image(str(logo), width=42)

            with text_col:

                st.markdown(
                    '<div class="sp-brand-name">'
                    'SmartPark AI</div>'
                    '<div class="sp-brand-description">'
                    'Parking management system</div>',
                    unsafe_allow_html=True
                )

        with home:

            st.button(
                "Home",
                key="header_home",
                type=(
                    "primary"
                    if current == "Overview"
                    else "secondary"
                ),
                width="stretch",
                on_click=navigate,
                args=("Overview",)
            )

        for column, group in [
            (parking, "Parking"),
            (operations, "Operations"),
            (research, "Research")
        ]:

            with column:

                group_pages = NAVIGATION_GROUPS[group]

                with st.popover(
                    group,
                    use_container_width=True
                ):

                    for label, target in group_pages.items():

                        st.button(
                            label,
                            key=f"header_{target}",
                            type=(
                                "primary"
                                if current == target
                                else "secondary"
                            ),
                            width="stretch",
                            on_click=navigate,
                            args=(target,)
                        )

    return current
