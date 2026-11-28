"""SmartPark AI parking-first homepage."""

from pathlib import Path
from html import escape
import json
import streamlit as st

from src.ui_components import (
    parking_metrics,
    parking_grid
)


def open_page(target):

    st.session_state["requested_page"] = target


def render_homepage(project_dir):

    root = Path(project_dir)

    st.html("""
    <style>

    .sp-home-intro {
        padding: 24px 0 20px;
        max-width: 850px;
    }

    .sp-home-intro h1 {
        color: #102D24;
        font-size: clamp(32px, 4vw, 48px);
        font-weight: 700;
        letter-spacing: -1.5px;
        line-height: 1.15;
        margin: 0 0 16px;
    }

    .sp-home-intro p {
        color: #475569;
        font-size: 17px;
        line-height: 1.7;
        margin: 0;
    }

    .sp-camera-title {
        color: #102D24;
        font-size: 20px;
        font-weight: 650;
        margin-top: 12px;
    }

    .sp-camera-details {
        color: #475569;
        font-size: 14px;
        line-height: 1.7;
        margin-bottom: 12px;
    }

    .sp-service-title {
        font-size: 18px;
        color: #102D24;
        font-weight: 650;
        margin-bottom: 6px;
    }

    .sp-service-description {
        font-size: 14px;
        color: #475569;
        line-height: 1.6;
    }

    .st-key-homepage_actions button,
    .st-key-homepage_locations button,
    .st-key-homepage_services button {
        border-radius: 5px !important;
        min-height: 44px;
        font-weight: 550;
    }

    @media (max-width: 600px) {

        .sp-home-intro {
            padding-top: 10px;
        }

        .sp-home-intro h1 {
            font-size: 32px;
        }

        .sp-home-intro p {
            font-size: 15px;
        }
    }

    </style>
    """)

    # --------------------------------------------------------
    # PRIMARY HEADING
    # --------------------------------------------------------

    st.html(
        '<section class="sp-home-intro">'
        '<h1>Find available parking spaces</h1>'
        '<p>Check parking occupancy at monitored locations '
        'using camera-based detection.</p>'
        '</section>'
    )

    with st.container(key="homepage_actions"):

        left, right, space = st.columns([2, 2, 3])

        left.button(
            "Check parking availability",
            key="home_check_parking",
            type="primary",
            use_container_width=True,
            on_click=open_page,
            args=("Live CCTV Monitoring",)
        )

        right.button(
            "Explore navigation",
            key="home_explore_navigation",
            use_container_width=True,
            on_click=open_page,
            args=("Smart Navigation",)
        )

    st.divider()

    # --------------------------------------------------------
    # MONITORED PARKING LOCATIONS
    # --------------------------------------------------------

    st.subheader("Monitored parking locations")

    st.caption(
        "Golden Spur Parking Lot, "
        "University of South Carolina"
    )

    cameras = [
        (
            "Cam3",
            "Camera 3",
            "camera3_config.json",
            "camera3_reference.png"
        ),
        (
            "Cam4",
            "Camera 4",
            "camera4_config.json",
            "camera4_reference.jpg"
        )
    ]

    with st.container(key="homepage_locations"):

        columns = st.columns(2)

        for column, camera in zip(columns, cameras):

            camera_id, name, config_name, image_name = camera

            config_path = (
                root / "live_cameras/config" / config_name
            )

            image_path = (
                root / "live_cameras/snapshots" / image_name
            )

            with column:

                with st.container(border=True):

                    if image_path.is_file():

                        st.image(
                            str(image_path),
                            width="stretch"
                        )

                        st.caption(
                            "Saved reference image. "
                            "Not current parking availability."
                        )

                    else:

                        st.warning(
                            "Reference image unavailable."
                        )

                    st.html(
                        '<div class="sp-camera-title">'
                        + escape(name)
                        + '</div>'
                    )

                    try:

                        config = json.loads(
                            config_path.read_text(
                                encoding="utf-8"
                            )
                        )

                        total = int(config["total_slots"])

                        st.html(
                            '<div class="sp-camera-details">'
                            f'{total} mapped parking spaces'
                            '<br>Periodic snapshot monitoring'
                            '</div>'
                        )

                    except (
                        OSError,
                        ValueError,
                        KeyError,
                        TypeError
                    ):

                        st.warning(
                            "Camera configuration unavailable."
                        )

                    st.button(
                        "Open camera monitoring",
                        key=f"home_monitor_{camera_id}",
                        width="stretch",
                        on_click=open_page,
                        args=("Live CCTV Monitoring",)
                    )

    st.caption(
        "Camera availability and snapshot freshness "
        "can vary. Current occupancy is available "
        "on the monitoring page."
    )

    st.divider()

    # --------------------------------------------------------
    # PARKING SERVICES
    # --------------------------------------------------------

    st.subheader("Parking services")

    services = [
        (
            "Analyze a parking image",
            "Detect available, occupied and uncertain "
            "spaces from a parking image.",
            "Image Detection"
        ),
        (
            "Driver parking tools",
            "Review parking detection results and "
            "available-space recommendations.",
            "Driver Dashboard"
        ),
        (
            "Parking navigation",
            "Explore shortest-path routing on the "
            "demonstration parking map.",
            "Smart Navigation"
        ),
        (
            "Parking management",
            "Review occupancy information and "
            "export parking reports.",
            "Admin Dashboard"
        )
    ]

    with st.container(key="homepage_services"):

        for index, service in enumerate(services):

            title, description, target = service

            details, action = st.columns(
                [4, 1.4],
                vertical_alignment="center"
            )

            with details:

                st.html(
                    '<div class="sp-service-title">'
                    + escape(title)
                    + '</div>'
                    '<div class="sp-service-description">'
                    + escape(description)
                    + '</div>'
                )

            with action:

                st.button(
                    "Open",
                    key=f"home_service_{index}",
                    width="stretch",
                    on_click=open_page,
                    args=(target,)
                )

            st.divider()

    # --------------------------------------------------------
    # PREVIOUS SESSION DETECTION
    # --------------------------------------------------------

    output = st.session_state.get("parking_output")

    if output is not None:

        st.subheader("Latest session detection")

        st.caption(
            "Results from the most recently analyzed "
            "parking image in this session. "
            "These are not live camera results."
        )

        parking_metrics(output["summary"])

        parking_grid(output["results"])

        st.button(
            "View detection results",
            key="home_session_results",
            on_click=open_page,
            args=("Driver Dashboard",)
        )

        st.divider()

    # --------------------------------------------------------
    # RESEARCH AND FOOTER
    # --------------------------------------------------------

    with st.expander("Research and evaluation"):

        st.write(
            "SmartPark AI uses MobileNetV2 and selective "
            "HOG-SVM verification for parking occupancy "
            "classification."
        )

        st.button(
            "View model evaluation",
            key="home_model_evaluation",
            on_click=open_page,
            args=("Model Analytics",)
        )

        st.button(
            "View system testing",
            key="home_system_testing",
            on_click=open_page,
            args=("System Testing",)
        )

        st.button(
            "Project information",
            key="home_project_information",
            on_click=open_page,
            args=("About Project",)
        )

    st.divider()

    st.caption("SmartPark AI | Academic demonstration")

    st.caption(
        "Camera predictions are experimental. "
        "Parking availability is not guaranteed. "
        "Navigation uses a demonstration map. "
        "Parking reservations are not supported."
    )
