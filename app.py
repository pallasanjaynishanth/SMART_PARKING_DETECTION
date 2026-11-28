
from pathlib import Path
import json
import time
import tempfile

import cv2
import numpy as np
import pandas as pd
import streamlit as st

from src.parking_engine import ParkingEngine
from src.live_camera_ui import render_live_camera_page

from src.ui_components import (
    apply_styles,
    page_header,
    parking_metrics,
    occupancy_chart,
    parking_grid
)


PROJECT_DIR = Path(__file__).resolve().parent

DEMO_DIR = PROJECT_DIR / "demo_data"
RESULTS_DIR = PROJECT_DIR / "results"
VIDEO_DIR = PROJECT_DIR / "videos"


st.set_page_config(
    page_title="SmartPark AI",
    page_icon=str(PROJECT_DIR / "assets/favicon.png"),
    layout="wide",
    initial_sidebar_state="collapsed"
)

apply_styles()


@st.cache_resource
def load_engine():
    return ParkingEngine()


@st.cache_data
def get_demo_pairs():

    return [
        str(path.relative_to(DEMO_DIR))
        for path in sorted(DEMO_DIR.rglob("*.jpg"))
        if path.with_suffix(".xml").exists()
    ]


try:
    engine = load_engine()

except Exception as error:

    st.error(f"Unable to load AI engine: {error}")
    st.stop()


if "parking_output" not in st.session_state:

    st.session_state.parking_output = None




from src.website_navigation import render_navigation

page = render_navigation(PROJECT_DIR)



def display_detection(output):

    summary = output["summary"]

    parking_metrics(summary)

    left, right = st.columns([2, 1])

    with left:

        st.subheader("Parking Detection")

        st.image(
            output["image"],
            channels="BGR",
            width="stretch"
        )

    with right:

        st.subheader("Occupancy Analysis")

        st.plotly_chart(
            occupancy_chart(summary),
            width="stretch"
        )

    st.subheader("Parking Slot Status")

    parking_grid(output["results"])

    st.caption(
        "Green: Available | Red: Occupied | "
        "Yellow: Uncertain"
    )

    if output["recommendations"]:

        best = output["recommendations"][0]

        st.success(
            f"Recommended parking slot: "
            f"{best['slot_id']}"
        )

        st.caption(
            "Recommendation uses image-space "
            "distance from the selected entrance."
        )

    else:

        st.warning("No verified available slots.")

    st.download_button(
        "Download Parking Report",
        data=json.dumps(summary, indent=4),
        file_name="parking_report.json",
        mime="application/json"
    )


# OVERVIEW


if page == "Overview":

    from src.homepage import render_homepage
    render_homepage(PROJECT_DIR)


# IMAGE DETECTION

elif page == "Image Detection":

    page_header(
        "Image Detection",
        "Analyze parking occupancy using the hybrid AI model."
    )

    mode = st.radio(
        "Input source",
        ["Demo Dataset", "Upload Image and XML"],
        horizontal=True
    )

    image_bgr = None
    xml_path = None
    uploaded_xml = None

    if mode == "Demo Dataset":

        pairs = get_demo_pairs()

        if not pairs:

            st.error("Demo dataset not found.")
            st.stop()

        selected = st.selectbox(
            "Select parking image",
            pairs
        )

        image_path = DEMO_DIR / selected

        xml_path = image_path.with_suffix(".xml")

        image_bgr = cv2.imread(str(image_path))

    else:

        uploaded_image = st.file_uploader(
            "Parking image",
            type=["jpg", "jpeg", "png"]
        )

        uploaded_xml = st.file_uploader(
            "Matching parking layout XML",
            type=["xml"]
        )

        if uploaded_image is not None:

            image_bgr = cv2.imdecode(
                np.frombuffer(
                    uploaded_image.getvalue(),
                    dtype=np.uint8
                ),
                cv2.IMREAD_COLOR
            )

    if image_bgr is not None:

        st.image(
            image_bgr,
            channels="BGR",
            caption="Input parking image",
            width="stretch"
        )

        height, width = image_bgr.shape[:2]

        st.subheader("Entrance Position")

        col1, col2 = st.columns(2)

        entrance_x = col1.slider(
            "Entrance X",
            0, width - 1, width // 2
        )

        entrance_y = col2.slider(
            "Entrance Y",
            0, height - 1,
            max(0, height - 20)
        )

        ready = (
            xml_path is not None
            or uploaded_xml is not None
        )

        if st.button(
            "Run SmartPark AI Detection",
            type="primary",
            disabled=not ready,
            width="stretch"
        ):

            try:

                with st.spinner(
                    "Analyzing parking spaces..."
                ):

                    start = time.perf_counter()

                    if mode == "Demo Dataset":

                        output = engine.process_image(
                            image_bgr,
                            xml_path,
                            entrance=(
                                entrance_x,
                                entrance_y
                            )
                        )

                    else:

                        with tempfile.TemporaryDirectory() as tmp:

                            layout_path = (
                                Path(tmp) / "layout.xml"
                            )

                            layout_path.write_bytes(
                                uploaded_xml.getvalue()
                            )

                            output = engine.process_image(
                                image_bgr,
                                layout_path,
                                entrance=(
                                    entrance_x,
                                    entrance_y
                                )
                            )

                    elapsed = (
                        time.perf_counter() - start
                    )

                    from src.parking_data import publish_output
                    publish_output(
                        st.session_state,
                        'image',
                        output
                    )
                    st.session_state.parking_output = output

                st.success(
                    f"Detection completed in "
                    f"{elapsed:.3f} seconds."
                )

            except Exception as error:

                st.error(f"Detection failed: {error}")

    if st.session_state.parking_output is not None:

        st.divider()

        st.caption("Last completed detection")

        display_detection(
            st.session_state.parking_output
        )



# ADMIN DASHBOARD

elif page == "Admin Dashboard":

    from src.dashboard_data_ui import (
        select_dashboard_source,
        render_refreshable_dashboard
    )

    dashboard_source = select_dashboard_source('admin')

    if dashboard_source == 'image':
        page_header(
            "Admin Dashboard",
            "Parking management, monitoring and analytics."
        )

        output = st.session_state.parking_output

        if output is None:

            st.info(
                "Run Image Detection first to populate "
                "the Admin Dashboard."
            )

        else:

            summary = output["summary"]

            parking_metrics(summary)

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Occupancy Rate",
                f"{summary['occupancy_rate']:.2f}%"
            )

            c2.metric(
                "Availability Rate",
                f"{summary['availability_rate']:.2f}%"
            )

            c3.metric(
                "AI Engine",
                "Online"
            )

            st.divider()

            left, right = st.columns([2, 1])

            with left:

                st.subheader("Parking Monitoring")

                st.image(
                    output["image"],
                    channels="BGR",
                    width="stretch"
                )

            with right:

                st.subheader("Occupancy Analysis")

                st.plotly_chart(
                    occupancy_chart(summary),
                    width="stretch"
                )

            st.divider()

            st.subheader("Parking Slot Management")

            parking_grid(output["results"])

            st.caption(
                "Green: Available | Red: Occupied | "
                "Yellow: Uncertain"
            )

            st.subheader("Parking Slot Details")

            slot_data = pd.DataFrame(output["results"])

            filter_col, search_col = st.columns(2)

            with filter_col:

                status_filter = st.selectbox(
                    "Filter by status",
                    ["All", "Available", "Occupied", "Uncertain"],
                    key="admin_status_filter"
                )

            with search_col:

                search_slot = st.text_input(
                    "Search slot ID",
                    placeholder="Example: 100",
                    key="admin_slot_search"
                )

            filtered_data = slot_data.copy()

            if not filtered_data.empty:

                if status_filter != "All":

                    filtered_data = filtered_data[
                        filtered_data["status"] == status_filter
                    ]

                if search_slot.strip():

                    filtered_data = filtered_data[
                        filtered_data["slot_id"].astype(str).str.contains(
                            search_slot.strip(),
                            regex=False
                        )
                    ]

            display_columns = [
                col for col in ["slot_id", "status"]
                if col in filtered_data.columns
            ]

            st.dataframe(
                filtered_data[display_columns],
                hide_index=True,
                width="stretch"
            )

            st.caption(
                f"Showing {len(filtered_data)} "
                f"of {len(slot_data)} parking slots."
            )

            if summary["uncertain_count"] > 0:

                st.warning(
                    f"{summary['uncertain_count']} parking slots "
                    "require further verification."
                )

            else:

                st.success("No uncertain parking predictions.")

            if summary["available_count"] == 0:

                st.error("Parking is currently full or has no verified vacancy.")

            st.divider()

            st.subheader("Download Parking Reports")

            report_col1, report_col2 = st.columns(2)

            with report_col1:

                st.download_button(
                    "Download Slot Report (CSV)",
                    data=slot_data[display_columns].to_csv(index=False),
                    file_name="admin_parking_slots.csv",
                    mime="text/csv",
                    width="stretch"
                )

            with report_col2:

                st.download_button(
                    "Download Summary (JSON)",
                    data=json.dumps(summary, indent=4),
                    file_name="admin_parking_summary.json",
                    mime="application/json",
                    width="stretch"
                )

        st.divider()

        st.subheader("Historical Occupancy Analysis")

        history_path = RESULTS_DIR / "video_occupancy_history.csv"

        if history_path.exists():

            history = pd.read_csv(history_path)

            st.caption(
                "Historical data from the recorded demonstration video."
            )

            st.line_chart(
                history.set_index("video_time_seconds")[
                    ["available", "occupied", "uncertain"]
                ],
                color=["#22C55E", "#EF4444", "#EAB308"]
            )

            h1, h2, h3 = st.columns(3)

            h1.metric(
                "Peak Occupancy",
                f"{history['occupancy_rate'].max():.1f}%"
            )

            h2.metric(
                "Average Occupancy",
                f"{history['occupancy_rate'].mean():.1f}%"
            )

            h3.metric(
                "Recorded Frames",
                len(history)
            )

            st.download_button(
                "Download Occupancy History",
                data=history.to_csv(index=False),
                file_name="occupancy_history.csv",
                mime="text/csv"
            )

        else:

            st.info("Occupancy history is not available.")

        st.divider()

        st.subheader("AI System Information")

        s1, s2, s3 = st.columns(3)

        s1.metric("Engine Status", "Online")
        s2.metric("Demo Images", len(get_demo_pairs()))
        s3.metric("Input Resolution", "128 × 128")

        st.success(
            "Hybrid MobileNetV2 + Selective HOG-SVM Verification"
        )

        with st.expander("Model Configuration"):

            st.json(engine.config)

        st.caption(
            "This dashboard displays the last completed detection "
            "and recorded video history, not a live CCTV feed."
        )

    else:
        st.header('Admin Dashboard')
        render_refreshable_dashboard('admin', dashboard_source, engine, PROJECT_DIR)



# DRIVER DASHBOARD


elif page == "Driver Dashboard":

    from src.dashboard_data_ui import (
        select_dashboard_source,
        render_refreshable_dashboard
    )

    dashboard_source = select_dashboard_source('driver')

    if dashboard_source == 'image':
        page_header(
            "Driver Dashboard",
            "Find verified available parking spaces."
        )

        output = st.session_state.parking_output

        if output is None:

            st.info(
                "Open Image Detection and analyze a "
                "parking image to find available spaces."
            )

        else:

            summary = output["summary"]
            recommendations = output["recommendations"]

            parking_metrics(summary)

            st.divider()

            if recommendations:

                best = recommendations[0]

                st.subheader("Recommended Parking Space")

                st.success(
                    f"Parking Slot P{best['slot_id']} is recommended."
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Recommended Slot",
                    f"P{best['slot_id']}"
                )

                c2.metric(
                    "Image-space Distance",
                    f"{float(best['distance_pixels']):.2f} px"
                )

                c3.metric(
                    "Parking Status",
                    "Available"
                )

                st.caption(
                    "Available candidates are verified using "
                    "MobileNetV2 and HOG-SVM."
                )

            else:

                st.warning(
                    "No verified available parking spaces."
                )

                if summary["uncertain_count"] > 0:

                    st.info(
                        "Uncertain parking spaces are excluded "
                        "from recommendations."
                    )

            st.divider()

            st.subheader("Parking Availability Map")

            left, right = st.columns([2, 1])

            with left:

                st.image(
                    output["image"],
                    channels="BGR",
                    width="stretch"
                )

            with right:

                st.plotly_chart(
                    occupancy_chart(summary),
                    width="stretch"
                )

            st.caption(
                "Green: Available | Red: Occupied | "
                "Yellow: Uncertain | Cyan: Recommended"
            )

            st.subheader("Parking Slot Status")

            parking_grid(output["results"])

            st.divider()

            if recommendations:

                st.subheader("Nearest Available Parking Spaces")

                recommendation_df = pd.DataFrame(
                    recommendations
                )

                top_five = recommendation_df.head(5).copy()

                top_five = top_five[
                    ["slot_id", "distance_pixels", "status"]
                ]

                top_five.columns = [
                    "Parking Slot",
                    "Distance (px)",
                    "Status"
                ]

                st.dataframe(
                    top_five,
                    hide_index=True,
                    width="stretch"
                )

                st.divider()

                st.subheader("Choose Your Parking Space")

                available_ids = [
                    str(item["slot_id"])
                    for item in recommendations
                ]

                selected_slot = st.selectbox(
                    "Select an available parking slot",
                    options=available_ids,
                    format_func=lambda x: f"Parking Slot P{x}",
                    key="driver_selected_slot"
                )

                selected = next(
                    item for item in recommendations
                    if str(item["slot_id"]) == selected_slot
                )

                a, b, c = st.columns(3)

                a.metric(
                    "Selected Slot",
                    f"P{selected_slot}"
                )

                b.metric(
                    "Distance",
                    f"{float(selected['distance_pixels']):.2f} px"
                )

                c.metric(
                    "Status",
                    "Available"
                )

                if st.button(
                    "Confirm Parking Selection",
                    type="primary",
                    width="stretch"
                ):

                    st.success(
                        f"Parking Slot P{selected_slot} selected."
                    )

                    st.info(
                        "Selection is for guidance only. "
                        "The parking space is not reserved."
                    )

                driver_report = {
                    "selected_slot": selected_slot,
                    "status": "Available",
                    "distance_pixels": float(
                        selected["distance_pixels"]
                    ),
                    "total_slots": summary["total_slots"],
                    "available_slots": summary["available_count"],
                    "reserved": False
                }

                st.download_button(
                    "Download Parking Recommendation",
                    data=json.dumps(driver_report, indent=4),
                    file_name="parking_recommendation.json",
                    mime="application/json",
                    width="stretch"
                )

            st.divider()

            st.subheader("Smart Navigation")

            st.info(
                "Open Smart Navigation from the sidebar "
                "to explore the A* shortest-path demonstration."
            )

            st.caption(
                "The A* navigation demonstration uses a separate "
                "eight-slot parking layout. Image-space distances "
                "are measured in pixels, not real-world meters."
            )

            st.caption(
                "Parking availability is based on the last "
                "analyzed image and may change."
            )

        from src.recommendation_ui import render_image_recommendations
        render_image_recommendations(st.session_state.get('parking_output'))

    else:
        st.header('Driver Dashboard')
        render_refreshable_dashboard('driver', dashboard_source, engine, PROJECT_DIR)

    from src.source_navigation_ui import render_navigation_link
    render_navigation_link()


# VIDEO MONITORING


elif page == "Video Monitoring":

    from src.video_monitoring_ui import render_video_monitoring
    render_video_monitoring(PROJECT_DIR)


# SMART NAVIGATION



elif page == "Live CCTV Monitoring":

    render_live_camera_page(
        engine,
        PROJECT_DIR
    )


# SMART NAVIGATION

elif page == "Smart Navigation":

    from src.source_navigation_ui import render_source_navigation
    navigation_interface = st.radio('Navigation interface', ['Source-aware navigation', 'Original demonstration'], horizontal=True, key='navigation_interface_mode')
    if navigation_interface == 'Source-aware navigation':
        render_source_navigation(PROJECT_DIR)
    else:
        import math
        import heapq
        import matplotlib.pyplot as plt

        import src.recovered_functions as nav

        from src.navigation_ui import draw_navigation_map

        nav.math = math
        nav.heapq = heapq

        page_header(
            "Smart Navigation",
            "Interactive A* shortest-path parking guidance."
        )

        st.info(
            "This is an interactive eight-slot demonstration "
            "layout, separate from the PKLot camera layout."
        )

        PROJECT_DIR = Path(__file__).resolve().parent

        config_path = (
            PROJECT_DIR
            / "navigation"
            / "navigation_config.json"
        )

        with open(config_path, "r") as f:
            nav_config = json.load(f)

        nodes = nav_config["nodes"]
        edges = nav_config["edges"]

        graph = nav.create_navigation_graph(
            nodes,
            edges
        )

        default_statuses = [
            "Occupied",
            "Occupied",
            "Available",
            "Occupied",
            "Occupied",
            "Uncertain",
            "Occupied",
            "Available"
        ]

        status_codes = {
            "Available": 0,
            "Occupied": 1,
            "Uncertain": -1
        }

        # Initialize parking slot states
        for i in range(8):

            key = f"nav_slot_{i+1}"

            if key not in st.session_state:

                st.session_state[key] = default_statuses[i]

        def reset_navigation():

            for i in range(8):

                st.session_state[
                    f"nav_slot_{i+1}"
                ] = default_statuses[i]

        def set_all_occupied():

            for i in range(8):

                st.session_state[
                    f"nav_slot_{i+1}"
                ] = "Occupied"

        def set_all_available():

            for i in range(8):

                st.session_state[
                    f"nav_slot_{i+1}"
                ] = "Available"

        st.subheader("Parking Layout Controls")

        b1, b2, b3 = st.columns(3)

        b1.button(
            "Reset Layout",
            on_click=reset_navigation,
            use_container_width=True
        )

        b2.button(
            "All Occupied",
            on_click=set_all_occupied,
            use_container_width=True
        )

        b3.button(
            "All Available",
            on_click=set_all_available,
            use_container_width=True
        )

        controls = st.columns(4)

        results = []

        for i in range(8):

            with controls[i % 4]:

                status = st.selectbox(
                    f"Parking Slot P{i+1}",
                    ["Available", "Occupied", "Uncertain"],
                    key=f"nav_slot_{i+1}"
                )

            results.append({
                "slot_id": str(i+1),
                "prediction": status_codes[status],
                "status": status
            })

        available = sum(
            r["prediction"] == 0 for r in results
        )

        occupied = sum(
            r["prediction"] == 1 for r in results
        )

        uncertain = sum(
            r["prediction"] == -1 for r in results
        )

        st.divider()

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Slots", len(results))
        c2.metric("Available", available)
        c3.metric("Occupied", occupied)
        c4.metric("Uncertain", uncertain)

        recommendations = nav.recommend_with_navigation(
            results,
            nodes,
            graph,
            entrance=nav_config["entrance"]
        )

        selected = None

        if recommendations:

            choices = ["Automatic Recommendation"] + [
                str(r["slot_id"])
                for r in recommendations
            ]

            destination = st.selectbox(
                "Choose parking destination",
                choices,
                format_func=lambda x: (
                    x if x == "Automatic Recommendation"
                    else f"Parking Slot P{x}"
                ),
                key="navigation_destination"
            )

            if destination == "Automatic Recommendation":

                selected = recommendations[0]

            else:

                selected = next(
                    r for r in recommendations
                    if str(r["slot_id"]) == destination
                )

        st.subheader("Interactive Navigation Map")

        fig = draw_navigation_map(
            nodes,
            edges,
            results,
            selected
        )

        st.pyplot(fig)

        plt.close(fig)

        st.caption(
            "Green: Available | Red: Occupied | "
            "Yellow: Uncertain | Cyan: Navigation route"
        )

        if selected:

            st.success(
                f"Route found to Parking Slot "
                f"P{selected['slot_id']}"
            )

            d1, d2, d3 = st.columns(3)

            d1.metric(
                "Destination",
                f"P{selected['slot_id']}"
            )

            d2.metric(
                "Path Distance",
                f"{selected['distance']:.2f}"
            )

            d3.metric(
                "Route Segments",
                len(selected["path"]) - 1
            )

            st.caption("Distance is measured in map units.")

            st.subheader("Navigation Instructions")

            st.write(
                " → ".join(selected["path"])
            )

            st.subheader("Reachable Available Slots")

            table = pd.DataFrame(recommendations)

            st.dataframe(
                table[["slot_id", "distance", "status"]],
                hide_index=True,
                width="stretch"
            )

            report = {
                "algorithm": "A*",
                "map_type": "demonstration",
                "destination": selected["slot_id"],
                "path": selected["path"],
                "distance": selected["distance"],
                "distance_unit": "map_units",
                "reserved": False
            }

            st.download_button(
                "Download Navigation Report",
                data=json.dumps(report, indent=4),
                file_name="navigation_report.json",
                mime="application/json"
            )

        else:

            st.warning(
                "No reachable verified available parking slots."
            )

            st.info(
                "Occupied and uncertain parking spaces "
                "are excluded from navigation recommendations."
            )

        st.caption(
            "This simulation does not provide real-world GPS "
            "navigation or reserve parking spaces."
        )


# MODEL ANALYTICS

elif page == "Model Analytics":

    page_header(
        "Model Analytics",
        "Experimental performance of parking AI models."
    )

    files = {
        "Final Model Comparison":
            "final_model_comparison.csv",

        "Hybrid Model Evaluation":
            "hybrid_exploratory_comparison.csv",

        "Robustness Testing":
            "hybrid_robustness_results.csv",

        "Prediction Speed":
            "hybrid_speed_comparison.csv",

        "Weather Comparison":
            "final_weather_comparison.csv"
    }

    selected = st.selectbox(
        "Select experiment",
        list(files)
    )

    path = RESULTS_DIR / files[selected]

    if path.exists():

        st.dataframe(
            pd.read_csv(path),
            hide_index=True,
            width="stretch"
        )

    else:

        st.warning("Experiment file not found.")

    st.subheader("Experimental Graphs")

    graphs = sorted(
        (RESULTS_DIR / "graphs").glob("*.png")
    )

    if graphs:

        graph = st.selectbox(
            "Select graph",
            graphs,
            format_func=lambda path: (
                path.stem.replace("_", " ").title()
            )
        )

        st.image(
            str(graph),
            width="stretch"
        )


# SYSTEM TESTING

elif page == "System Testing":

    page_header(
        "System Testing",
        "Verified backend and algorithm test results."
    )

    test_files = {
        "Backend Integration":
            "backend_integration_tests.csv",

        "Parking Recommendation":
            "recommendation_test_cases.csv",

        "Video Processing":
            "video_test_cases.csv",

        "A* Navigation":
            "navigation_test_cases.csv"
    }

    for title, filename in test_files.items():

        with st.expander(title, expanded=True):

            path = RESULTS_DIR / filename

            if path.exists():

                data = pd.read_csv(path)

                st.dataframe(
                    data,
                    hide_index=True,
                    width="stretch"
                )

                if "Result" in data.columns:

                    passed = (
                        data["Result"] == "PASS"
                    ).sum()

                    st.metric(
                        "Tests Passed",
                        f"{passed}/{len(data)}"
                    )

            else:

                st.warning("Test results not found.")


# ABOUT PROJECT

elif page == "About Project":

    page_header(
        "About SmartPark AI",
        "Intelligent parking detection and recommendation."
    )

    st.markdown("""
    ### Project Methodology

    SmartPark AI combines MobileNetV2 and HOG-SVM
    for parking occupancy classification.

    MobileNetV2 identifies candidate available spaces.
    HOG-SVM selectively verifies those candidates.

    Disagreements are classified as Uncertain.

    ### Dataset

    - PKLot dataset
    - 7,000 training samples
    - 1,500 validation samples
    - 1,500 testing samples
    - Sunny, cloudy and rainy conditions

    ### Main Technologies

    Python, TensorFlow, OpenCV, Scikit-learn,
    Scikit-image, Streamlit and Plotly.

    ### Limitations

    - Parking layouts require predefined polygons.
    - Severe image noise reduces model performance.
    - Zero observed false vacancies does not
      guarantee zero future errors.
    - A* navigation uses a demonstration map.
    - Recorded video monitoring is not a live
      CCTV connection.
    """)

    _project_config = engine.config
    st.subheader("Model configuration")
    if isinstance(_project_config, dict):
        _config_rows = [
            {"Parameter": str(k).replace("_", " ").title(),
             "Value": json.dumps(v) if isinstance(v, (dict, list)) else str(v)}
            for k, v in _project_config.items()
        ]
        st.dataframe(pd.DataFrame(_config_rows), hide_index=True)
    else:
        st.write(_project_config)
