
import json
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

from src.video_dashboard_ui import load_recorded_video
from src.ui_components import (
    parking_metrics,
    parking_grid,
    occupancy_chart
)
from src.live_analytics import congestion_status


def render_video_monitoring(project_dir):

    root = Path(project_dir)

    st.header("Video Monitoring")

    st.warning(
        "Historical recording. These predictions do not "
        "represent current parking availability."
    )

    try:
        data = load_recorded_video(str(root))
        history = data.get_history()
    except Exception:
        st.error("Recorded video data failed validation.")
        return

    st.caption(
        "PUCPR parking lot | 100 parking spaces | "
        "60 frames | 30 seconds"
    )

    # VIDEO PLAYBACK

    st.subheader("Parking video playback")

    videos = {
        "Original parking video": "parking_demo.mp4",
        "Previous detection video": "smartpark_detected.mp4",
        "Previous final SmartPark video": "smartpark_final.mp4"
    }

    selected_video = st.selectbox(
        "Select playback video",
        list(videos),
        key="monitor_playback_video"
    )

    video_path = root / "videos" / videos[selected_video]

    if video_path.is_file():
        st.video(str(video_path))
    else:
        st.warning("Video file unavailable.")

    st.caption(
        "Playback is independent of frame analysis. "
        "Previous processed videos retain their original overlays "
        "and may differ from the recovered predictions."
    )

    # RECORDING OVERVIEW

    st.divider()
    st.subheader("Recording overview")

    average = float(history["occupancy_rate"].mean())
    peak = float(history["occupancy_rate"].max())
    minimum = float(history["occupancy_rate"].min())

    columns = st.columns(4)

    columns[0].metric("Recorded frames", len(history))
    columns[1].metric("Average occupancy", f"{average:.2f}%")
    columns[2].metric("Peak occupancy", f"{peak:.0f}%")
    columns[3].metric("Minimum occupancy", f"{minimum:.0f}%")

    # FRAME ANALYSIS

    st.divider()
    st.subheader("Frame-by-frame analysis")

    frame_id = st.slider(
        "Select recorded frame",
        min_value=0,
        max_value=59,
        value=0,
        step=1,
        key="video_frame_selector"
    )

    try:
        output = data.get_frame(frame_id)
    except Exception:
        st.error("Unable to load the selected frame.")
        return

    summary = output["summary"]
    results = output["results"]
    video_time = output["video_time_seconds"]

    st.caption(
        f"Frame {frame_id} of 59 | "
        f"Video time: {video_time:.1f} seconds"
    )

    parking_metrics(summary)

    st.markdown(
        "**Recorded congestion:** "
        + congestion_status(summary)
    )

    st.progress(
        min(1.0, max(0.0, summary["occupancy_rate"] / 100))
    )

    st.subheader("Parking space visualization")

    st.image(
        output["image"],
        channels="BGR",
        width="stretch"
    )

    with st.expander("View original recorded frame"):
        st.image(
            output["original_image"],
            channels="BGR",
            width="stretch"
        )

    # PARKING STATUS FILTER

    st.subheader("Individual parking spaces")

    status = st.selectbox(
        "Parking status",
        ["All", "Available", "Occupied", "Uncertain"],
        key="monitor_slot_status"
    )

    filtered = sorted(
        [
            row for row in results
            if status == "All" or row["status"] == status
        ],
        key=lambda row: int(row["slot_id"])
    )

    st.caption(f"Showing {len(filtered)} of 100 monitored spaces")

    if filtered:
        parking_grid(filtered)
    else:
        st.info("No spaces match the selected status.")

    table = pd.DataFrame(
        [
            {
                "Parking slot": row["slot_id"],
                "Status": row["status"]
            }
            for row in filtered
        ],
        columns=["Parking slot", "Status"]
    )

    st.dataframe(
        table,
        hide_index=True,
        width="stretch"
    )

    # HISTORICAL SLOT INSPECTION

    st.subheader("Available spaces in this frame")

    available = sorted(
        [
            row["slot_id"]
            for row in results
            if row["status"] == "Available"
        ],
        key=int
    )

    if available:
        selected_slot = st.selectbox(
            "Inspect a historically available space",
            available,
            key=f"monitor_available_slot_{frame_id}"
        )

        st.write(
            f"Parking space {selected_slot} was classified "
            f"as available at {video_time:.1f} seconds."
        )
    else:
        st.info(
            "No parking spaces were classified "
            "as available in this frame."
        )

    st.caption(
        "Historical inspection only. Reservations, live "
        "recommendations and route guidance are disabled."
    )

    # OCCUPANCY DISTRIBUTION

    st.divider()
    st.subheader("Occupancy distribution")

    st.plotly_chart(
        occupancy_chart(summary),
        width="stretch",
        key="monitor_distribution"
    )

    # OCCUPANCY TRENDS

    st.subheader("Parking occupancy trends")

    figure = px.line(
        history,
        x="video_time_seconds",
        y=["available", "occupied", "uncertain"],
        color_discrete_map={
            "available": "#047857",
            "occupied": "#B91C1C",
            "uncertain": "#B45309"
        },
        labels={
            "video_time_seconds": "Video time (seconds)",
            "value": "Parking spaces",
            "variable": "Status"
        },
        template="plotly_white"
    )

    figure.update_yaxes(range=[0, 100])
    figure.add_vline(x=video_time, line_dash="dash")

    st.plotly_chart(
        figure,
        width="stretch",
        key="monitor_counts_trend"
    )

    figure = px.line(
        history,
        x="video_time_seconds",
        y="occupancy_rate",
        labels={
            "video_time_seconds": "Video time (seconds)",
            "occupancy_rate": "Occupancy (%)"
        },
        template="plotly_white"
    )

    figure.update_traces(line_color="#047857")
    figure.update_yaxes(range=[0, 100])
    figure.add_vline(x=video_time, line_dash="dash")

    st.plotly_chart(
        figure,
        width="stretch",
        key="monitor_occupancy_trend"
    )

    # AI PERFORMANCE

    st.divider()
    st.subheader("AI processing performance")

    average_processing = float(
        history["processing_time_seconds"].mean()
    )

    processing_fps = (
        1 / average_processing
        if average_processing > 0 else 0
    )

    selected_row = history.loc[
        history["frame"] == frame_id
    ].iloc[0]

    columns = st.columns(3)

    columns[0].metric(
        "Average processing time",
        f"{average_processing:.3f} sec"
    )

    columns[1].metric(
        "Recorded processing speed",
        f"{processing_fps:.2f} FPS"
    )

    columns[2].metric(
        "Selected frame processing",
        f"{selected_row['processing_time_seconds']:.3f} sec"
    )

    figure = px.line(
        history,
        x="video_time_seconds",
        y="processing_time_seconds",
        labels={
            "video_time_seconds": "Video time (seconds)",
            "processing_time_seconds": "Processing seconds"
        },
        template="plotly_white"
    )

    figure.update_traces(line_color="#475569")
    figure.add_vline(x=video_time, line_dash="dash")

    st.plotly_chart(
        figure,
        width="stretch",
        key="monitor_processing_trend"
    )

    st.caption(
        "Measurements describe the recorded recovery run, "
        "not video playback speed or current server performance."
    )

    # HISTORY FILTERS

    st.divider()
    st.subheader("Recorded occupancy history")

    history_filter = st.selectbox(
        "Filter occupancy records",
        [
            "All Frames",
            "Low Congestion",
            "Moderate Congestion",
            "High Congestion",
            "Parking Full",
            "Uncertain Slots Present"
        ],
        key="monitor_history_filter"
    )

    rate = history["occupancy_rate"]

    masks = {
        "All Frames": pd.Series(True, index=history.index),
        "Low Congestion": rate < 50,
        "Moderate Congestion": (rate >= 50) & (rate < 80),
        "High Congestion": (rate >= 80) & (rate < 100),
        "Parking Full": rate >= 100,
        "Uncertain Slots Present": history["uncertain"] > 0
    }

    filtered_history = history.loc[
        masks[history_filter]
    ].copy()

    st.caption(
        f"Showing {len(filtered_history)} of {len(history)} frames"
    )

    st.dataframe(
        filtered_history,
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Congestion filters use occupied-space percentages. "
        "Uncertain spaces are reported separately."
    )

    # REPORTS

    st.divider()
    st.subheader("Download monitoring reports")

    history_export = history.copy()
    history_export["historical_only"] = True

    frame_export = pd.DataFrame([
        {
            "frame": frame_id,
            "video_time_seconds": video_time,
            "slot_id": row["slot_id"],
            "prediction": row["prediction"],
            "status": row["status"],
            "historical_only": True
        }
        for row in results
    ])

    complete_export = data.slots.copy()
    complete_export["historical_only"] = True

    report = {
        "source": "recorded_video",
        "historical_only": True,
        "dataset": "recovered_predictions",
        "total_frames": int(len(history)),
        "total_slots": 100,
        "average_occupancy": average,
        "peak_occupancy": peak,
        "minimum_occupancy": minimum,
        "average_processing_seconds": average_processing,
        "processing_fps": processing_fps,
        "historical_count_matches": int(
            data.metadata["historical_count_matches"]
        ),
        "independent_accuracy_validation": False,
        "recommendations_enabled": False,
        "navigation_enabled": False,
        "selected_frame": {
            "frame": frame_id,
            "video_time_seconds": video_time,
            "summary": summary,
            "slots": frame_export.to_dict("records")
        }
    }

    columns = st.columns(2)

    columns[0].download_button(
        "Download occupancy history",
        history_export.to_csv(index=False),
        file_name="recorded_video_history.csv",
        mime="text/csv",
        key="monitor_history_csv"
    )

    columns[1].download_button(
        "Download selected frame",
        frame_export.to_csv(index=False),
        file_name=f"recorded_frame_{frame_id}.csv",
        mime="text/csv",
        key="monitor_frame_csv"
    )

    columns[0].download_button(
        "Download all parking predictions",
        complete_export.to_csv(index=False),
        file_name="recorded_video_all_predictions.csv",
        mime="text/csv",
        key="monitor_all_predictions"
    )

    columns[1].download_button(
        "Download JSON report",
        json.dumps(report, indent=2),
        file_name="recorded_video_report.json",
        mime="application/json",
        key="monitor_report_json"
    )

    st.caption(
        f"Historical count agreement: "
        f"{data.metadata['historical_count_matches']} "
        f"of {len(history)} frames. "
        "Count agreement is not classification accuracy."
    )
