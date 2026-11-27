
import json
from pathlib import Path

import cv2
import pandas as pd
import streamlit as st

from src.live_camera import LiveCameraEngine

from src.ui_components import (
    page_header,
    parking_metrics,
    occupancy_chart,
    parking_grid
)


CAMERA_IDS = ["Cam3", "Cam4"]

CAMERA_LABELS = {
    "Cam3": "USC Camera 3",
    "Cam4": "USC Camera 4"
}


# =========================================
# SNAPSHOT RESOURCES
# =========================================

def get_camera_snapshots(project_dir, camera_id):

    camera_dir = Path(project_dir) / "live_cameras"

    if camera_id == "Cam3":

        reference = (
            camera_dir /
            "snapshots/camera3_reference.png"
        )

        validation_dir = (
            camera_dir /
            "validation/camera3/images"
        )

        prefix = "camera3_"

    elif camera_id == "Cam4":

        reference = (
            camera_dir /
            "snapshots/camera4_reference.jpg"
        )

        validation_dir = (
            camera_dir /
            "validation/images"
        )

        prefix = "camera4_"

    else:

        raise ValueError("Unsupported camera")

    options = {}

    if reference.exists():

        options["Reference Snapshot"] = reference

    for path in sorted(validation_dir.glob("*")):

        if (
            path.name.startswith(prefix)
            and path.suffix.lower() in
            [".jpg", ".jpeg", ".png"]
        ):

            options[
                f"Validation - {path.name}"
            ] = path

    return options


# =========================================
# SESSION STATE
# =========================================

def initialize_camera_state(engine, project_dir):

    if "multi_cctv_state" not in st.session_state:

        cameras = {}

        for camera_id in CAMERA_IDS:

            cameras[camera_id] = LiveCameraEngine(
                engine,
                project_dir,
                camera_id=camera_id
            )

        st.session_state.multi_cctv_state = {
            "engines": cameras,
            "outputs": {},
            "sources": {},
            "history": []
        }

    return st.session_state.multi_cctv_state


# =========================================
# COMBINED SUMMARY
# =========================================

def combine_camera_outputs(outputs):

    results = []

    for camera_id, output in outputs.items():

        for result in output["results"]:

            row = dict(result)

            row["camera_id"] = camera_id

            results.append(row)

    results.sort(
        key=lambda row: int(row["slot_id"])
    )

    slot_ids = [
        int(row["slot_id"])
        for row in results
    ]

    if len(slot_ids) != len(set(slot_ids)):

        raise ValueError("Duplicate parking slot IDs")

    available = [
        row["slot_id"]
        for row in results
        if row["prediction"] == 0
    ]

    occupied = [
        row["slot_id"]
        for row in results
        if row["prediction"] == 1
    ]

    uncertain = [
        row["slot_id"]
        for row in results
        if row["prediction"] == -1
    ]

    total = len(results)

    summary = {
        "total_slots": total,
        "available_count": len(available),
        "occupied_count": len(occupied),
        "uncertain_count": len(uncertain),
        "available_slots": available,
        "occupied_slots": occupied,
        "uncertain_slots": uncertain,

        "occupancy_rate": round(
            100 * len(occupied) / total, 2
        ) if total else 0.0,

        "availability_rate": round(
            100 * len(available) / total, 2
        ) if total else 0.0
    }

    return summary, results


# =========================================
# SNAPSHOT PROCESSING
# =========================================

def process_camera_snapshot(
    state,
    camera_id,
    snapshot_path
):

    camera = state["engines"][camera_id]

    frame = cv2.imread(str(snapshot_path))

    if frame is None:

        raise ValueError(
            f"Unable to read {snapshot_path.name}"
        )

    output = camera.process_snapshot(frame)

    output["camera_id"] = camera_id

    state["outputs"][camera_id] = output

    state["sources"][camera_id] = str(snapshot_path)

    summary = output["summary"]

    if output["snapshot_updated"]:

        state["history"].append({
            "camera_id": camera_id,
            "processed_at": output["processed_at"],
            "source": snapshot_path.name,

            "total_slots":
                int(summary["total_slots"]),

            "available":
                int(summary["available_count"]),

            "occupied":
                int(summary["occupied_count"]),

            "uncertain":
                int(summary["uncertain_count"]),

            "occupancy_rate":
                float(summary["occupancy_rate"]),

            "processing_time":
                float(output["processing_time"]),

            "snapshot_hash":
                output["snapshot_hash"]
        })

    return output


# =========================================
# INDIVIDUAL CAMERA DISPLAY
# =========================================

def display_camera_output(
    camera_id,
    output,
    source
):

    st.subheader(CAMERA_LABELS[camera_id])

    st.caption(
        f"Analyzed snapshot: {Path(source).name}"
    )

    summary = output["summary"]

    parking_metrics(summary)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Processing Time",
        f"{output['processing_time']:.3f} sec"
    )

    c2.metric(
        "Snapshot Status",
        "New" if output["snapshot_updated"]
        else "Duplicate"
    )

    c3.metric(
        "Occupancy Rate",
        f"{summary['occupancy_rate']:.2f}%"
    )

    st.caption(
        f"Processed at (UTC): {output['processed_at']}"
    )

    left, right = st.columns(2)

    with left:

        st.markdown("**Original Camera Snapshot**")

        st.image(
            output["original_image"],
            channels="BGR",
            use_container_width=True
        )

    with right:

        st.markdown("**AI Parking Detection**")

        st.image(
            output["image"],
            channels="BGR",
            use_container_width=True
        )

    st.markdown("**Parking Slot Status**")

    parking_grid(output["results"])


# =========================================
# MAIN CCTV DASHBOARD
# =========================================

def render_saved_camera_page(engine, project_dir):

    project_dir = Path(project_dir)

    page_header(
        "Live CCTV Monitoring",
        "Multi-camera AI parking occupancy monitoring."
    )

    st.warning(
        "Experimental monitoring. Driver "
        "recommendations are disabled."
    )

    st.info(
        "Saved snapshot mode. External camera "
        "requests and automatic refresh are disabled."
    )

    try:

        state = initialize_camera_state(
            engine,
            project_dir
        )

    except Exception as error:

        st.error(
            f"Camera initialization failed: {error}"
        )

        return

    # -------------------------------------
    # CAMERA INFORMATION
    # -------------------------------------

    st.subheader("Camera Network")

    c1, c2, c3 = st.columns(3)

    c1.metric("Configured Cameras", 2)

    c2.metric(
        "Total Mapped Slots",
        sum(
            camera.config["total_slots"]
            for camera in state["engines"].values()
        )
    )

    c3.metric(
        "Monitoring Mode",
        "Snapshot"
    )

    left, right = st.columns(2)

    for column, camera_id in zip(
        [left, right],
        CAMERA_IDS
    ):

        with column:

            camera = state["engines"][camera_id]

            st.markdown(
                f"### {CAMERA_LABELS[camera_id]}"
            )

            st.success("Backend Ready")

            st.write(
                f"Location: {camera.config['location']}"
            )

            st.write(
                f"Resolution: "
                f"{camera.width} x {camera.height}"
            )

            st.write(
                "Slots: P14-P26"
                if camera_id == "Cam3"
                else "Slots: P01-P13"
            )

    st.divider()

    # -------------------------------------
    # MONITORING CONTROLS
    # -------------------------------------

    st.subheader("Camera Controls")

    mode = st.radio(
        "Select Monitoring Mode",
        [
            "Camera 3",
            "Camera 4",
            "Both Cameras"
        ],
        index=2,
        horizontal=True,
        key="multi_cctv_mode"
    )

    if mode == "Camera 3":

        selected_cameras = ["Cam3"]

    elif mode == "Camera 4":

        selected_cameras = ["Cam4"]

    else:

        selected_cameras = ["Cam3", "Cam4"]

    selected_paths = {}

    columns = st.columns(len(selected_cameras))

    for column, camera_id in zip(
        columns,
        selected_cameras
    ):

        with column:

            options = get_camera_snapshots(
                project_dir,
                camera_id
            )

            if not options:

                st.error(
                    f"No snapshots for {camera_id}"
                )

                continue

            selection = st.selectbox(
                f"{CAMERA_LABELS[camera_id]} Snapshot",
                list(options.keys()),
                key=f"multi_snapshot_{camera_id}"
            )

            selected_paths[camera_id] = (
                options[selection]
            )

    # -------------------------------------
    # RUN DETECTION
    # -------------------------------------

    failed_cameras = set()

    if st.button(
        "Run CCTV Detection",
        type="primary",
        use_container_width=True,
        key="multi_cctv_detect",
        disabled=(
            len(selected_paths)
            != len(selected_cameras)
        )
    ):

        for camera_id, path in selected_paths.items():

            try:

                with st.spinner(
                    f"Analyzing {camera_id}..."
                ):

                    output = process_camera_snapshot(
                        state,
                        camera_id,
                        path
                    )

                st.success(
                    f"{camera_id} detection completed"
                )

            except Exception as error:

                failed_cameras.add(camera_id)

                st.error(
                    f"{camera_id} failed: {error}"
                )

    # -------------------------------------
    # SELECT VALID CURRENT OUTPUTS
    # -------------------------------------

    outputs = {}

    for camera_id in selected_cameras:

        if camera_id in failed_cameras:

            continue

        if camera_id not in state["outputs"]:

            continue

        if camera_id not in selected_paths:

            continue

        if state["sources"].get(camera_id) != str(
            selected_paths[camera_id]
        ):

            continue

        outputs[camera_id] = (
            state["outputs"][camera_id]
        )

    if not outputs:

        st.info(
            "Select snapshots and run CCTV detection."
        )

        return

    if len(outputs) != len(selected_cameras):

        st.warning(
            "Results are incomplete. Combined metrics "
            "include only successfully analyzed snapshots."
        )

    # -------------------------------------
    # COMBINED PARKING OVERVIEW
    # -------------------------------------

    st.divider()

    st.subheader(
        "Combined Parking Overview"
        if len(outputs) == 2
        else "Parking Overview"
    )

    summary, results = combine_camera_outputs(
        outputs
    )

    parking_metrics(summary)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Analyzed Cameras",
        len(outputs)
    )

    c2.metric(
        "Availability Rate",
        f"{summary['availability_rate']:.2f}%"
    )

    c3.metric(
        "Occupancy Rate",
        f"{summary['occupancy_rate']:.2f}%"
    )

    st.caption(
        "Combined values describe the selected saved "
        "snapshots, not synchronized live occupancy."
    )

    left, right = st.columns([1, 2])

    with left:

        st.plotly_chart(
            occupancy_chart(summary),
            use_container_width=True
        )

    with right:

        st.markdown("**Combined Parking Slot Grid**")

        parking_grid(results)

    # -------------------------------------
    # CAMERA IMAGE ANALYSIS
    # -------------------------------------

    st.divider()

    st.subheader("Camera Snapshot Analysis")

    tabs = st.tabs([
        CAMERA_LABELS[camera_id]
        for camera_id in outputs
    ])

    for tab, camera_id in zip(
        tabs,
        outputs.keys()
    ):

        with tab:

            display_camera_output(
                camera_id,
                outputs[camera_id],
                state["sources"][camera_id]
            )

    # -------------------------------------
    # INDIVIDUAL SLOT TABLE
    # -------------------------------------

    st.divider()

    st.subheader("Parking Slot Analysis")

    slot_table = pd.DataFrame([
        {
            "Camera": row["camera_id"],

            "Slot ID":
                f"P{int(row['slot_id']):02d}",

            "Prediction":
                int(row["prediction"]),

            "Status":
                row["status"]
        }

        for row in results
    ])

    f1, f2 = st.columns(2)

    camera_filter = f1.selectbox(
        "Filter Camera",
        ["All Cameras"] + list(outputs.keys()),
        key="multi_camera_filter"
    )

    status_filter = f2.selectbox(
        "Filter Status",
        [
            "All Statuses",
            "Available",
            "Occupied",
            "Uncertain"
        ],
        key="multi_status_filter"
    )

    filtered = slot_table.copy()

    if camera_filter != "All Cameras":

        filtered = filtered[
            filtered["Camera"] == camera_filter
        ]

    if status_filter != "All Statuses":

        filtered = filtered[
            filtered["Status"] == status_filter
        ]

    st.dataframe(
        filtered,
        hide_index=True,
        use_container_width=True
    )

    # -------------------------------------
    # MONITORING HISTORY
    # -------------------------------------

    st.divider()

    st.subheader("Camera Monitoring History")

    history = pd.DataFrame(
        state["history"]
    )

    if not history.empty:

        history_filter = st.selectbox(
            "History Camera",
            ["All Cameras", "Cam3", "Cam4"],
            key="multi_history_filter"
        )

        history_view = history.copy()

        if history_filter != "All Cameras":

            history_view = history_view[
                history_view["camera_id"]
                == history_filter
            ]

        st.metric(
            "Recorded Snapshot Changes",
            len(history_view)
        )

        for camera_id in CAMERA_IDS:

            camera_history = history_view[
                history_view["camera_id"]
                == camera_id
            ]

            if camera_history.empty:

                continue

            st.markdown(
                f"**{CAMERA_LABELS[camera_id]} History**"
            )

            trend = camera_history[
                ["available", "occupied", "uncertain"]
            ].reset_index(drop=True)

            trend.index = range(
                1, len(trend) + 1
            )

            trend.index.name = "Snapshot"

            st.line_chart(trend)

        st.dataframe(
            history_view.drop(
                columns=["snapshot_hash"]
            ),
            hide_index=True,
            use_container_width=True
        )

    else:

        st.info("No monitoring history available.")

    st.caption(
        "History is session-based. Consecutive "
        "duplicate images are excluded separately "
        "for each camera."
    )

    # -------------------------------------
    # DOWNLOAD REPORTS
    # -------------------------------------

    st.divider()

    st.subheader("Download CCTV Reports")

    report = {
        "project": "SmartPark AI",
        "monitoring_mode": "Saved Snapshot",
        "validation_status": "experimental",
        "driver_recommendations_enabled": False,

        "total_cameras": len(outputs),

        "combined_summary": summary,

        "cameras": {
            camera_id: {
                "source": Path(
                    state["sources"][camera_id]
                ).name,

                "processed_at":
                    output["processed_at"],

                "processing_time":
                    output["processing_time"],

                "snapshot_updated":
                    output["snapshot_updated"],

                "summary":
                    output["summary"]
            }

            for camera_id, output in outputs.items()
        },

        "parking_slots":
            slot_table.to_dict(orient="records")
    }

    d1, d2, d3 = st.columns(3)

    d1.download_button(
        "Download Slot CSV",
        data=slot_table.to_csv(index=False),
        file_name="multicamera_slots.csv",
        mime="text/csv",
        use_container_width=True
    )

    d2.download_button(
        "Download Summary JSON",
        data=json.dumps(report, indent=4),
        file_name="multicamera_summary.json",
        mime="application/json",
        use_container_width=True
    )

    d3.download_button(
        "Download History CSV",
        data=history.to_csv(index=False),
        file_name="multicamera_history.csv",
        mime="text/csv",
        disabled=history.empty,
        use_container_width=True
    )

    st.divider()

    st.info(
        "Both cameras use the original hybrid "
        "MobileNetV2 + HOG-SVM model with "
        "camera-specific preprocessing."
    )


# =========================================
# ONLINE AND SAVED CCTV SOURCE SELECTOR
# =========================================

def render_live_camera_page(engine, project_dir):

    from src.online_camera_ui import (
        render_online_camera_page
    )

    st.title("Live CCTV Monitoring")

    source_mode = st.radio(
        "Camera Image Source",
        ["Online Cameras", "Saved Snapshots"],
        index=0,
        horizontal=True,
        key="cctv_source_mode_v2"
    )

    if source_mode == "Online Cameras":

        render_online_camera_page(
            engine,
            project_dir
        )

    else:

        render_saved_camera_page(
            engine,
            project_dir
        )
