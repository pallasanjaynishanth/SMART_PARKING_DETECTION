
import json
import pandas as pd
import streamlit as st
import plotly.express as px

from src.video_data import RecordedVideoData

from src.ui_components import (
    parking_metrics,
    parking_grid,
    occupancy_chart
)

from src.live_analytics import congestion_status


@st.cache_resource(show_spinner=False)
def load_recorded_video(project_dir):
    return RecordedVideoData(project_dir)


def render_recorded_video_dashboard(role, project_dir):

    if role not in ("driver", "admin"):
        raise ValueError("Unsupported dashboard role")

    st.header(
        "Driver Dashboard"
        if role == "driver"
        else "Admin Dashboard"
    )

    st.subheader("Recorded parking analysis")

    st.warning(
        "Historical recording. These predictions do not "
        "represent current parking availability."
    )

    try:
        data = load_recorded_video(str(project_dir))

    except Exception:
        st.error(
            "Recorded video data could not be loaded "
            "or failed validation."
        )
        return

    st.caption(
        "PUCPR parking lot | 100 monitored spaces | "
        "60 recorded frames | 30-second video"
    )

    frame_id = st.slider(
        "Recorded video frame",
        min_value=0,
        max_value=59,
        value=0,
        step=1,
        key=f"{role}_recorded_frame"
    )

    try:
        output = data.get_frame(frame_id)

    except Exception:
        st.error("The selected video frame could not be loaded.")
        return

    summary = output["summary"]
    results = output["results"]

    st.caption(
        f"Frame {frame_id} of 59 | "
        f"Video time: {output['video_time_seconds']:.1f} seconds"
    )

    parking_metrics(summary)

    st.markdown(
        "**Recorded congestion:** "
        + congestion_status(summary)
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

    st.subheader("Individual parking spaces")

    status = st.selectbox(
        "Parking status",
        ["All", "Available", "Occupied", "Uncertain"],
        key=f"{role}_recorded_status"
    )

    filtered = [
        row for row in results
        if status == "All" or row["status"] == status
    ]

    filtered = sorted(
        filtered,
        key=lambda row: int(row["slot_id"])
    )

    st.caption(
        f"Showing {len(filtered)} of 100 monitored spaces"
    )

    if filtered:

        parking_grid(filtered)

    else:

        st.info("No spaces match the selected status.")

    table = pd.DataFrame([
        {
            "Parking slot": row["slot_id"],
            "Status": row["status"]
        }
        for row in filtered
    ], columns=["Parking slot", "Status"])

    st.dataframe(
        table,
        hide_index=True,
        width="stretch"
    )

    if role == "driver":

        available = [
            row for row in results
            if row["status"] == "Available"
        ]

        st.subheader("Available spaces in this frame")

        if available:

            available = sorted(
                available,
                key=lambda row: int(row["slot_id"])
            )

            selected = st.selectbox(
                "Inspect a historically available space",
                [row["slot_id"] for row in available],
                key=f"driver_recorded_slot_{frame_id}"
            )

            selected_row = next(
                row for row in available
                if row["slot_id"] == selected
            )

            st.write(
                f"Parking space {selected}: "
                f"{selected_row['status']} at "
                f"{output['video_time_seconds']:.1f} seconds."
            )

        else:

            st.info(
                "No parking spaces were classified "
                "as available in this frame."
            )

        st.caption(
            "This is historical inspection only. "
            "Reservations, live recommendations and "
            "route guidance are not enabled."
        )

    if role == "admin":

        st.subheader("Recorded occupancy distribution")

        st.plotly_chart(
            occupancy_chart(summary),
            width="stretch",
            key="admin_recorded_distribution"
        )

        history = data.get_history()

        st.subheader("Recorded occupancy history")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Recorded frames",
            len(history)
        )

        col2.metric(
            "Average occupancy",
            f"{history['occupancy_rate'].mean():.2f}%"
        )

        col3.metric(
            "Peak occupancy",
            f"{history['occupancy_rate'].max():.0f}%"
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

        figure.update_traces(
            line_color="#047857"
        )

        figure.update_yaxes(range=[0, 100])

        figure.add_vline(
            x=output["video_time_seconds"],
            line_dash="dash"
        )

        st.plotly_chart(
            figure,
            width="stretch",
            key="admin_recorded_history_chart"
        )

        st.dataframe(
            history,
            hide_index=True,
            width="stretch"
        )

        st.caption(
            "Statistics describe the recovered recording, "
            "not current parking demand."
        )

        history_export = history.copy()
        history_export["historical_only"] = True

        st.download_button(
            "Download complete recorded history",
            history_export.to_csv(index=False),
            file_name="recorded_parking_history.csv",
            mime="text/csv",
            key="admin_recorded_history_csv"
        )

    st.subheader("Selected frame reports")

    report = {
        "source": "recorded_video",
        "historical_only": True,
        "frame": frame_id,
        "video_time_seconds": output["video_time_seconds"],
        "summary": summary,
        "recommendations_enabled": False,
        "navigation_enabled": False,
        "slots": [
            {
                "slot_id": row["slot_id"],
                "prediction": row["prediction"],
                "status": row["status"]
            }
            for row in results
        ]
    }

    export = pd.DataFrame(report["slots"])

    export["frame"] = frame_id

    export["video_time_seconds"] = (
        output["video_time_seconds"]
    )

    export["historical_only"] = True

    col1, col2 = st.columns(2)

    with col1:

        st.download_button(
            "Download frame CSV",
            export.to_csv(index=False),
            file_name=f"recorded_frame_{frame_id}.csv",
            mime="text/csv",
            key=f"{role}_recorded_csv"
        )

    with col2:

        st.download_button(
            "Download frame JSON",
            json.dumps(report, indent=2),
            file_name=f"recorded_frame_{frame_id}.json",
            mime="application/json",
            key=f"{role}_recorded_json"
        )

    st.caption(
        "Recovered AI predictions. Historical count agreement: "
        "53 of 60 frames. This is not a measurement "
        "of classification accuracy."
    )
