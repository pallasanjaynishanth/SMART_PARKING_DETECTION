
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
    page_icon="🅿️",
    layout="wide",
    initial_sidebar_state="expanded"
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



with st.sidebar:

    st.markdown(
        '<div style="color:#22D3EE;'
        'font-size:32px;font-weight:800;">'
        'SmartPark AI</div>'
        '<div style="color:#94A3B8;font-size:12px;'
        'letter-spacing:1px;">'
        'INTELLIGENT PARKING SYSTEM</div>',
        unsafe_allow_html=True
    )

    st.divider()

    st.caption("WORKSPACE")

    pages = [
        'Overview',
        'Image Detection',
        'Admin Dashboard',
        'Driver Dashboard',
        'Video Monitoring',
        'Live CCTV Monitoring',
        'Smart Navigation',
        'Model Analytics',
        'System Testing',
        'About Project',
    ]

    page_icons = {
        'Overview': '🏠',
        'Image Detection': '📷',
        'Admin Dashboard': '🛡️',
        'Driver Dashboard': '🚘',
        'Video Monitoring': '🎥',
        'Live CCTV Monitoring': '📹',
        'Smart Navigation': '🧭',
        'Model Analytics': '📊',
        'System Testing': '🧪',
        'About Project': 'ℹ️',
    }

    if "requested_page" in st.session_state:

        st.session_state["main_navigation"] = (
            st.session_state.pop("requested_page")
        )

    page = st.radio(
        "Navigation",
        pages,
        format_func=lambda x: f"{page_icons[x]}  {x}",
        key="main_navigation",
        label_visibility="collapsed"
    )

    st.divider()

    st.caption("SYSTEM STATUS")

    st.success("AI Engine Online")

    st.caption("Hybrid MobileNetV2 + HOG-SVM")

    st.caption("Mode: Demonstration")

    st.divider()

    st.caption("SmartPark AI v1.0")
    st.caption("Intelligent Detection & Guidance")


def display_detection(output):

    summary = output["summary"]

    parking_metrics(summary)

    left, right = st.columns([2, 1])

    with left:

        st.subheader("Parking Detection")

        st.image(
            output["image"],
            channels="BGR",
            use_container_width=True
        )

    with right:

        st.subheader("Occupancy Analysis")

        st.plotly_chart(
            occupancy_chart(summary),
            use_container_width=True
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

    page_header(
        "Parking Overview",
        "Intelligent detection. Efficient parking."
    )

    st.markdown(
        '<div class="sp-hero">'
        '<h2 style="color:#F8FAFC;margin-top:0;">'
        'Welcome to SmartPark AI</h2>'
        '<p style="color:#CBD5E1;font-size:16px;">'
        'An intelligent parking management system '
        'powered by hybrid artificial intelligence, '
        'computer vision and A* pathfinding.'
        '</p>'
        '<p style="color:#22D3EE;font-size:13px;">'
        'DETECT • ANALYZE • RECOMMEND • NAVIGATE'
        '</p>'
        '</div>',
        unsafe_allow_html=True
    )

    def open_page(target):

        st.session_state["requested_page"] = target

    q1, q2, q3 = st.columns(3)

    q1.button(
        "Start Image Detection",
        type="primary",
        on_click=open_page,
        args=("Image Detection",),
        use_container_width=True
    )

    q2.button(
        "Open Driver Dashboard",
        on_click=open_page,
        args=("Driver Dashboard",),
        use_container_width=True
    )

    q3.button(
        "Open Smart Navigation",
        on_click=open_page,
        args=("Smart Navigation",),
        use_container_width=True
    )

    st.divider()

    st.subheader("Project Performance")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Training Samples", "7,000")

    c2.metric("Demo Images", len(get_demo_pairs()))

    c3.metric("Accepted Accuracy", "99.53%")

    c4.metric("Backend Tests", "13/13")

    st.caption(
        "Accepted accuracy is measured on the accepted "
        "predictions in the hybrid model test dataset."
    )

    a1, a2, a3 = st.columns(3)

    a1.metric("Hybrid Coverage", "99.27%")

    a2.metric("False Vacancies", "0")

    a3.metric("Test Samples", "1,500")

    st.caption(
        "Zero false vacancies were observed in the "
        "held-out test dataset. This does not guarantee "
        "zero errors in future environments."
    )

    st.divider()

    st.subheader("Latest Parking Detection")

    if st.session_state.parking_output is not None:

        display_detection(
            st.session_state.parking_output
        )

    else:

        st.info(
            "No parking image analyzed in this session. "
            "Start Image Detection to view parking results."
        )

    st.divider()

    st.subheader("Hybrid AI Architecture")

    st.graphviz_chart("""
    digraph SmartPark {

        graph [
            bgcolor="transparent",
            rankdir=TB,
            pad=0.3,
            nodesep=0.4,
            ranksep=0.5
        ];

        node [
            shape=box,
            style="rounded,filled",
            fillcolor="#1E293B",
            color="#334155",
            fontcolor="#F8FAFC",
            fontname="Arial",
            fontsize=12,
            margin=0.2
        ];

        edge [
            color="#22D3EE",
            fontcolor="#CBD5E1",
            fontname="Arial",
            fontsize=10
        ];

        Input [label="Parking Image + XML Layout"];

        Crop [label="Parking Slot Extraction"];

        Mobile [label="MobileNetV2 Prediction"];

        SVM [label="Selective HOG-SVM Verification"];

        Available [
            label="Available",
            fillcolor="#14532D",
            color="#22C55E"
        ];

        Occupied [
            label="Occupied",
            fillcolor="#7F1D1D",
            color="#EF4444"
        ];

        Uncertain [
            label="Uncertain",
            fillcolor="#713F12",
            color="#EAB308"
        ];

        Recommend [label="Image-space Recommendation"];

        Input -> Crop;
        Crop -> Mobile;

        Mobile -> Occupied [label="Occupied"];
        Mobile -> SVM [label="Available candidate"];

        SVM -> Available [label="Agreement"];
        SVM -> Uncertain [label="Disagreement"];

        Available -> Recommend;

        {rank=same; Available; Occupied; Uncertain;}
    }
    """)

    st.divider()

    st.subheader("System Modules")

    features = [
        (
            "📷 AI Parking Detection",
            "Classifies predefined parking spaces using "
            "MobileNetV2 and selective HOG-SVM verification."
        ),
        (
            "🛡️ Admin Dashboard",
            "Monitor occupancy, inspect parking statuses "
            "and export parking reports."
        ),
        (
            "🚘 Driver Dashboard",
            "Find available parking spaces and select "
            "a recommended parking destination."
        ),
        (
            "🎥 Video Monitoring",
            "Analyze recorded parking videos and "
            "frame-by-frame occupancy trends."
        ),
        (
            "🧭 Smart Navigation",
            "Explore interactive shortest-path routing "
            "using A* on a separate demonstration map."
        ),
        (
            "📊 Model Analytics",
            "Review model accuracy, robustness, "
            "processing speed and evaluation results."
        )
    ]

    feature_columns = st.columns(3)

    for i, (title, description) in enumerate(features):

        with feature_columns[i % 3]:

            html = (
                '<div class="sp-feature">'
                f'<div class="sp-feature-title">{title}</div>'
                '<div class="sp-feature-description">'
                f'{description}</div>'
                '</div>'
            )

            st.markdown(
                html,
                unsafe_allow_html=True
            )

    st.divider()

    st.caption(
        "SmartPark AI v1.0 | Hybrid Artificial Intelligence "
        "| Computer Vision | A* Navigation"
    )

    st.caption(
        "Academic demonstration system. No live CCTV, "
        "real-world GPS navigation or parking reservations."
    )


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
            use_container_width=True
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
            use_container_width=True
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
                use_container_width=True
            )

        with right:

            st.subheader("Occupancy Analysis")

            st.plotly_chart(
                occupancy_chart(summary),
                use_container_width=True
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
            use_container_width=True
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
                use_container_width=True
            )

        with report_col2:

            st.download_button(
                "Download Summary (JSON)",
                data=json.dumps(summary, indent=4),
                file_name="admin_parking_summary.json",
                mime="application/json",
                use_container_width=True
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



# DRIVER DASHBOARD


elif page == "Driver Dashboard":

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
                use_container_width=True
            )

        with right:

            st.plotly_chart(
                occupancy_chart(summary),
                use_container_width=True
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
                use_container_width=True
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
                use_container_width=True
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
                use_container_width=True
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


# VIDEO MONITORING


elif page == "Video Monitoring":

    page_header(
        "Video Monitoring",
        "Analyze parking occupancy across recorded video frames."
    )

    st.info(
        "Recorded video monitoring demonstration. "
        "This is not a live CCTV feed."
    )

    video_options = {
        "Final SmartPark AI Video": "smartpark_final.mp4",
        "Parking Detection Video": "smartpark_detected.mp4",
        "Original Parking Video": "parking_demo.mp4"
    }

    selected_video = st.selectbox(
        "Select video",
        list(video_options.keys())
    )

    video_path = VIDEO_DIR / video_options[selected_video]

    history_path = (
        RESULTS_DIR / "video_occupancy_history.csv"
    )

    if video_path.exists():

        st.subheader("Parking Video Playback")

        st.video(str(video_path))

    else:

        st.warning("Selected video file not found.")

    if history_path.exists():

        history = pd.read_csv(history_path)

        if history.empty:

            st.warning("Occupancy history is empty.")

        else:

            st.divider()

            st.subheader("Video Monitoring Overview")

            total_frames = len(history)

            peak = history["occupancy_rate"].max()

            minimum = history["occupancy_rate"].min()

            average = history["occupancy_rate"].mean()

            avg_processing = (
                history["processing_time_seconds"].mean()
            )

            processing_fps = (
                1 / avg_processing
                if avg_processing > 0 else 0
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Processed Frames", total_frames)

            c2.metric("Peak Occupancy", f"{peak:.1f}%")

            c3.metric("Average Occupancy", f"{average:.1f}%")

            c4.metric("Minimum Occupancy", f"{minimum:.1f}%")

            st.divider()

            st.subheader("Frame-by-Frame Analysis")

            frame_index = st.slider(
                "Select processed frame",
                min_value=0,
                max_value=total_frames - 1,
                value=0,
                key="video_frame_selector"
            )

            row = history.iloc[frame_index]

            frame_number = int(row["frame"])

            video_time = float(row["video_time_seconds"])

            occupancy = float(row["occupancy_rate"])

            st.caption(
                f"Frame {frame_number} | "
                f"Video time: {video_time:.2f} seconds"
            )

            # Extract frame from final processed video
            processed_video = VIDEO_DIR / "smartpark_final.mp4"

            if processed_video.exists():

                cap = cv2.VideoCapture(str(processed_video))

                try:

                    cap.set(
                        cv2.CAP_PROP_POS_MSEC,
                        video_time * 1000
                    )

                    success, frame = cap.read()

                finally:

                    cap.release()

                if success:

                    st.image(
                        frame,
                        channels="BGR",
                        use_container_width=True,
                        caption=f"Processed frame {frame_number}"
                    )

                else:

                    st.warning(
                        "Unable to extract the selected video frame."
                    )

            m1, m2, m3, m4 = st.columns(4)

            m1.metric("Total Slots", int(row["total_slots"]))

            m2.metric("Available", int(row["available"]))

            m3.metric("Occupied", int(row["occupied"]))

            m4.metric("Uncertain", int(row["uncertain"]))

            st.subheader("Parking Congestion")

            st.progress(
                min(1.0, max(0.0, occupancy / 100))
            )

            st.write(f"Occupancy Rate: {occupancy:.1f}%")

            if occupancy >= 100:

                st.error("Parking Full")

            elif occupancy >= 80:

                st.error("High Parking Congestion")

            elif occupancy >= 50:

                st.warning("Moderate Parking Congestion")

            else:

                st.success("Low Parking Congestion")

            recommended = row["recommended_slot"]

            if (
                int(row["available"]) > 0
                and pd.notna(recommended)
            ):

                st.success(
                    f"Recommended Parking Slot: "
                    f"P{int(recommended)}"
                )

            else:

                st.warning(
                    "No recommended parking slot for this frame."
                )

            st.divider()

            st.subheader("Parking Occupancy Trends")

            trend = history.set_index("video_time_seconds")

            st.line_chart(
                trend[["available", "occupied", "uncertain"]],
                color=["#22C55E", "#EF4444", "#EAB308"]
            )

            st.subheader("Occupancy Rate Over Time")

            st.line_chart(
                trend[["occupancy_rate"]],
                color="#38BDF8"
            )

            st.divider()

            st.subheader("AI Processing Performance")

            p1, p2, p3 = st.columns(3)

            p1.metric(
                "Average Processing Time",
                f"{avg_processing:.3f} sec"
            )

            p2.metric(
                "Processing Speed",
                f"{processing_fps:.2f} FPS"
            )

            p3.metric(
                "Selected Frame Time",
                f"{row['processing_time_seconds']:.3f} sec"
            )

            st.line_chart(
                trend[["processing_time_seconds"]],
                color="#A78BFA"
            )

            st.caption(
                "Processing FPS is measured from recorded "
                "inference times, not video playback speed."
            )

            st.divider()

            st.subheader("Occupancy History")

            filter_option = st.selectbox(
                "Filter occupancy records",
                [
                    "All Frames",
                    "Low Congestion",
                    "Moderate Congestion",
                    "High Congestion",
                    "Parking Full",
                    "Uncertain Slots Present"
                ]
            )

            filtered = history.copy()

            if filter_option == "Low Congestion":

                filtered = filtered[
                    filtered["occupancy_rate"] < 50
                ]

            elif filter_option == "Moderate Congestion":

                filtered = filtered[
                    (filtered["occupancy_rate"] >= 50)
                    & (filtered["occupancy_rate"] < 80)
                ]

            elif filter_option == "High Congestion":

                filtered = filtered[
                    (filtered["occupancy_rate"] >= 80)
                    & (filtered["occupancy_rate"] < 100)
                ]

            elif filter_option == "Parking Full":

                filtered = filtered[
                    filtered["occupancy_rate"] >= 100
                ]

            elif filter_option == "Uncertain Slots Present":

                filtered = filtered[
                    filtered["uncertain"] > 0
                ]

            st.caption(
                f"Showing {len(filtered)} of "
                f"{total_frames} frames"
            )

            st.dataframe(
                filtered,
                hide_index=True,
                use_container_width=True
            )

            st.divider()

            st.subheader("Download Monitoring Reports")

            report = {
                "monitoring_type": "Recorded Video",
                "total_frames": int(total_frames),
                "total_slots": int(history["total_slots"].max()),
                "peak_occupancy": float(peak),
                "average_occupancy": float(average),
                "minimum_occupancy": float(minimum),
                "average_processing_time": float(avg_processing),
                "processing_fps": float(processing_fps),
                "full_parking_frames": int(
                    (history["occupancy_rate"] >= 100).sum()
                )
            }

            r1, r2 = st.columns(2)

            r1.download_button(
                "Download Occupancy CSV",
                data=history.to_csv(index=False),
                file_name="video_occupancy_report.csv",
                mime="text/csv",
                use_container_width=True
            )

            r2.download_button(
                "Download Summary JSON",
                data=json.dumps(report, indent=4),
                file_name="video_monitoring_summary.json",
                mime="application/json",
                use_container_width=True
            )

    else:

        st.warning("Video occupancy history not found.")


# SMART NAVIGATION



elif page == "Live CCTV Monitoring":

    render_live_camera_page(
        engine,
        PROJECT_DIR
    )


# SMART NAVIGATION

elif page == "Smart Navigation":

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
            use_container_width=True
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
            use_container_width=True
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
            use_container_width=True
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
                    use_container_width=True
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

    st.json(engine.config)
