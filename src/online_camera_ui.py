
import time
import json
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from src.live_camera import LiveCameraEngine

from src.ui_components import (
    parking_metrics,
    occupancy_chart,
    parking_grid
)


CAMERA_URLS = {
    "Cam3": "https://api.mistall.com/v3/frame/5113/Cam3",
    "Cam4": "https://api.mistall.com/v3/frame/5113/Cam4"
}

REFRESH_SECONDS = 300


def initialize_state(engine, project_dir):

    if "online_cctv_v1" not in st.session_state:

        st.session_state.online_cctv_v1 = {
            "engines": {
                camera_id: LiveCameraEngine(
                    engine,
                    project_dir,
                    camera_id=camera_id
                )
                for camera_id in CAMERA_URLS
            },

            "outputs": {},
            "errors": {},
            "last_attempt": {},
            "last_success": {},
            "last_changed": {},
            "history": []
        }

    return st.session_state.online_cctv_v1


def update_camera(state, camera_id):

    from src.camera_events import record_event
    was_failed = camera_id in state["errors"]
    state["last_attempt"][camera_id] = time.time()

    try:

        camera = state["engines"][camera_id]

        output = camera.fetch_and_detect(
            CAMERA_URLS[camera_id]
        )

        now = datetime.now(
            timezone.utc
        ).isoformat()

        from src.parking_data import publish_output
        publish_output(
            st.session_state,
            camera_id,
            output,
            received_at=output.get('received_at')
        )
        state["outputs"][camera_id] = output

        state["last_success"][camera_id] = now

        state["errors"].pop(camera_id, None)

        if output["snapshot_updated"]:

            state["last_changed"][camera_id] = now

            summary = output["summary"]

            state["history"].append({
                "camera": camera_id,
                "received_at": now,
                "available": int(
                    summary["available_count"]
                ),
                "occupied": int(
                    summary["occupied_count"]
                ),
                "uncertain": int(
                    summary["uncertain_count"]
                ),
                "occupancy_rate": float(
                    summary["occupancy_rate"]
                ),
                "snapshot_hash":
                    output["snapshot_hash"]
            })

            # Limit session memory growth

            state["history"] = state["history"][-1000:]

        event = "recovered" if was_failed else (
            "updated" if output["snapshot_updated"]
            else "unchanged"
        )
        record_event(state, camera_id, event, now)

        return True

    except Exception as error:

        from src.parking_data import invalidate_source
        invalidate_source(
            st.session_state,
            camera_id
        )
        state["errors"][camera_id] = str(error)
        record_event(state, camera_id, "failed")

        return False


def display_camera(state, camera_id):

    st.subheader(f"USC Camera {camera_id[-1]}")

    output = state["outputs"].get(camera_id)

    error = state["errors"].get(camera_id)

    if error:

        st.error(f"Latest connection failed: {error}")

        if output is not None:

            st.warning(
                "Showing last successful snapshot. "
                "This image may be outdated."
            )

    elif output is not None:

        st.success("Last camera request successful")

    else:

        st.info("Waiting for first camera update")

    if output is None:

        return

    st.caption(
        "Last successful fetch (UTC): " +
        state["last_success"].get(camera_id, "-")
    )

    st.caption(
        "Last detected image change (UTC): " +
        state["last_changed"].get(camera_id, "-")
    )

    if output["snapshot_updated"]:

        st.success("New snapshot received")

    else:

        st.info(
            "Camera returned an unchanged snapshot."
        )

    parking_metrics(output["summary"])

    left, right = st.columns(2)

    with left:

        st.markdown("**Latest Camera Snapshot**")

        st.image(
            output["original_image"],
            channels="BGR",
            width="stretch"
        )

    with right:

        st.markdown("**AI Parking Detection**")

        st.image(
            output["image"],
            channels="BGR",
            width="stretch"
        )

    parking_grid(output["results"])

    st.caption(
        "AI processing time: "
        f"{output['processing_time']:.3f} seconds"
    )


def render_online_camera_page(engine, project_dir):

    st.subheader("Online CCTV Monitoring")

    st.warning(
        "Experimental parking detection. "
        "Driver recommendations are disabled."
    )

    st.info(
        "The camera provider supplies periodic "
        "snapshots, not continuous video."
    )

    try:

        state = initialize_state(
            engine,
            project_dir
        )

    except Exception as error:

        st.error(f"Initialization failed: {error}")

        return

    mode = st.radio(
        "Select Camera",
        ["Camera 3", "Camera 4", "Both Cameras"],
        index=2,
        horizontal=True,
        key="online_camera_mode"
    )

    if mode == "Camera 3":

        selected = ["Cam3"]

    elif mode == "Camera 4":

        selected = ["Cam4"]

    else:

        selected = ["Cam3", "Cam4"]

    permission = st.checkbox(
        "I have permission to automatically poll "
        "these camera endpoints.",
        key="online_poll_permission"
    )

    auto_refresh = st.toggle(
        "Automatic refresh every 5 minutes",
        value=False,
        disabled=not permission,
        key="online_auto_refresh"
    )

    auto_enabled = permission and auto_refresh

    interval = (
        REFRESH_SECONDS
        if auto_enabled
        else None
    )

    @st.fragment(run_every=interval)
    def monitoring_panel():

        c1, c2 = st.columns(2)

        with c1:

            if auto_enabled:

                st.success("Automatic refresh active")

            else:

                st.info("Manual refresh mode")

        with c2:

            st.metric(
                "Refresh Interval",
                "5 minutes" if auto_enabled else "Manual"
            )

        manual = st.button(
            "Fetch Latest Camera Images",
            type="primary",
            width="stretch",
            disabled=not permission,
            key="online_fetch_now"
        )

        now = time.time()

        due = [
            camera_id
            for camera_id in selected

            if now - state["last_attempt"].get(
                camera_id, 0
            ) >= REFRESH_SECONDS
        ]

        from src.camera_events import request_targets
        targets = request_targets(
            selected,
            state["last_attempt"],
            now,
            permission,
            manual,
            auto_enabled
        )
        if manual and permission and not targets:
            st.info("Please wait until the five-minute request interval has elapsed.")

        for camera_id in targets:

            with st.spinner(
                f"Fetching and analyzing {camera_id}..."
            ):

                update_camera(state, camera_id)

        if auto_enabled:

            st.caption(
                "Automatic updates run while this "
                "monitoring page is open."
            )

        valid_outputs = {
            camera_id: state["outputs"][camera_id]

            for camera_id in selected

            if camera_id in state["outputs"]
            and camera_id not in state["errors"]
        }

        st.divider()

        st.subheader("Parking Occupancy Overview")

        if len(valid_outputs) == len(selected):

            results = []

            for camera_id, output in valid_outputs.items():

                results.extend(output["results"])

            results.sort(
                key=lambda row: int(row["slot_id"])
            )

            slot_ids = [
                int(row["slot_id"])
                for row in results
            ]

            expected = (
                set(range(1, 27))
                if len(selected) == 2
                else set(range(14, 27))
                if selected[0] == "Cam3"
                else set(range(1, 14))
            )

            if (
                set(slot_ids) == expected
                and len(slot_ids) == len(expected)
            ):

                summary = engine.summarize(results)

                parking_metrics(summary)

                st.plotly_chart(
                    occupancy_chart(summary),
                    width="stretch"
                )

                parking_grid(results)

                st.caption(
                    "Latest successfully received "
                    "snapshots. Camera capture times "
                    "may differ."
                )

            else:

                st.error("Parking slot integrity error")

        else:

            st.warning(
                "Complete occupancy summary unavailable. "
                "One or more selected cameras have "
                "not returned a successful snapshot."
            )

        st.divider()

        tabs = st.tabs([
            f"USC Camera {camera_id[-1]}"
            for camera_id in selected
        ])

        for tab, camera_id in zip(tabs, selected):

            with tab:

                display_camera(state, camera_id)

        st.divider()

        st.subheader("Online Monitoring History")

        history = pd.DataFrame(state["history"])

        if not history.empty:

            for camera_id in selected:

                rows = history[
                    history["camera"] == camera_id
                ]

                if not rows.empty:

                    st.markdown(f"**{camera_id} Trends**")

                    st.line_chart(
                        rows.set_index("received_at")[
                            ["available",
                             "occupied",
                             "uncertain"]
                        ]
                    )

            st.dataframe(
                history.drop(
                    columns=["snapshot_hash"]
                ),
                hide_index=True,
                width="stretch"
            )

            st.download_button(
                "Download Online History",
                data=history.to_csv(index=False),
                file_name="online_cctv_history.csv",
                mime="text/csv"
            )

        else:

            st.info("No online monitoring history yet.")

    monitoring_panel()
