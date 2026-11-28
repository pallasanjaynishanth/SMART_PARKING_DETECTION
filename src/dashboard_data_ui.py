
import json
import pandas as pd
import streamlit as st

from src.parking_data import (
    get_output,
    snapshot_age
)

from src.ui_components import (
    parking_metrics,
    occupancy_chart,
    parking_grid
)


SOURCES = {'image': 'Latest analyzed image', 'Cam3': 'Live Camera 3', 'Cam4': 'Live Camera 4', 'both': 'Both live cameras', 'video': 'Recorded video'}


def select_dashboard_source(role):

    return st.selectbox(
        "Parking data source",
        options=list(SOURCES),
        format_func=lambda value: SOURCES[value],
        key=f"{role}_parking_source"
    )


def open_monitoring():

    st.session_state["requested_page"] = (
        "Live CCTV Monitoring"
    )


def collect_camera_data(state, source):

    camera_ids = (
        ["Cam3", "Cam4"]
        if source == "both"
        else [source]
    )

    records = {}
    missing = []
    stale = []

    for camera_id in camera_ids:

        record = get_output(state, camera_id)

        if record is None:

            missing.append(camera_id)
            continue

        try:
            age = snapshot_age(record)
        except (ValueError, KeyError, TypeError):

            missing.append(camera_id)
            continue

        if age > 600:
            stale.append(camera_id)

        records[camera_id] = record

    return records, missing, stale


def combine_camera_data(records):

    results = []

    for camera_id, record in records.items():

        for result in record["output"]["results"]:

            row = dict(result)

            row["camera_id"] = camera_id

            results.append(row)

    ids = [
        str(row["slot_id"])
        for row in results
    ]

    if len(ids) != len(set(ids)):

        raise ValueError(
            "Duplicate parking slot identifiers."
        )

    total = len(results)

    available = sum(
        row["status"] == "Available"
        for row in results
    )

    occupied = sum(
        row["status"] == "Occupied"
        for row in results
    )

    uncertain = sum(
        row["status"] == "Uncertain"
        for row in results
    )

    summary = {
        "total_slots": total,
        "available_count": available,
        "occupied_count": occupied,
        "uncertain_count": uncertain,
        "occupancy_rate": round(
            occupied / total * 100, 2
        ) if total else 0,
        "availability_rate": round(
            available / total * 100, 2
        ) if total else 0
    }

    return summary, results


def render_camera_dashboard(role, source):

    st.caption(
        "Experimental camera-based parking detection. "
        "Results are periodic snapshots, not continuous video."
    )

    records, missing, stale = collect_camera_data(
        st.session_state,
        source
    )

    st.button(
        "Open camera monitoring",
        key=f"{role}_open_monitoring",
        on_click=open_monitoring
    )

    if missing:

        st.warning(
            "No current result for: "
            + ", ".join(missing)
            + ". Open camera monitoring and fetch snapshots."
        )

    if stale:

        st.warning(
            "Older received results: "
            + ", ".join(stale)
            + ". Refresh before relying on these results."
        )

    if not records:

        st.info(
            "No camera detection results are available "
            "in this session."
        )

        return

    if missing:

        st.caption(
            "Partial results only. Missing cameras "
            "are excluded from the totals."
        )

    if stale:

        st.caption(
            "The displayed totals include older results."
        )

    try:

        summary, results = combine_camera_data(records)

    except ValueError as error:

        st.error(str(error))
        return

    parking_metrics(summary)

    from src.live_analytics import render_congestion
    render_congestion(summary, missing, stale)

    st.subheader("Parking camera results")

    tabs = st.tabs(list(records))

    for tab, (camera_id, record) in zip(
        tabs, records.items()
    ):

        with tab:

            output = record["output"]

            st.caption(
                "Received at: " + record["received_at"]
            )

            st.caption(
                "Receipt time does not establish "
                "the camera capture time."
            )

            st.image(
                output["image"],
                channels="BGR",
                width="stretch"
            )

            parking_grid(output["results"])

    st.subheader("Parking slot status")

    status_filter = st.selectbox(
        "Filter parking spaces",
        [
            "All",
            "Available",
            "Occupied",
            "Uncertain"
        ],
        key=f"{role}_camera_status_filter"
    )

    filtered = [
        row for row in results
        if status_filter == "All"
        or row["status"] == status_filter
    ]

    parking_grid(filtered)

    table = pd.DataFrame([
        {
            "Camera": row["camera_id"],
            "Parking slot": str(row["slot_id"]),
            "Status": row["status"]
        }
        for row in results
    ])

    if role == "driver":

        st.subheader("Available parking spaces")

        candidates = table[
            table["Status"] == "Available"
        ]

        st.dataframe(
            candidates,
            hide_index=True,
            width="stretch"
        )

        st.info(
            "Camera classifications are experimental. "
            "Driver recommendations and real-world route "
            "guidance remain disabled until validated."
        )

    else:

        st.subheader("Occupancy analysis")

        st.plotly_chart(
            occupancy_chart(summary),
            width="stretch",
            key=f"{role}_camera_chart"
        )

        st.subheader("Parking records")

        st.dataframe(
            table,
            hide_index=True,
            width="stretch"
        )

    st.subheader("Download parking report")

    report = {
        "source": source,
        "experimental": True,
        "partial": bool(missing),
        "missing_cameras": missing,
        "older_results": stale,
        "received_at": {
            camera_id: record["received_at"]
            for camera_id, record in records.items()
        },
        "summary": summary,
        "slots": table.to_dict("records")
    }

    st.download_button(
        "Download JSON report",
        data=json.dumps(report, indent=4),
        file_name=f"{role}_{source}_report.json",
        mime="application/json",
        key=f"{role}_camera_json"
    )

    export = table.copy()

    export["Received at"] = export["Camera"].map(
        report["received_at"]
    )

    export["Older result"] = export["Camera"].isin(stale)

    export["Experimental"] = True

    export["Partial report"] = bool(missing)

    st.download_button(
        "Download CSV report",
        data=export.to_csv(index=False),
        file_name=f"{role}_{source}_slots.csv",
        mime="text/csv",
        key=f"{role}_camera_csv"
    )

    if role == 'driver':
        from src.recommendation_ui import render_camera_candidates
        render_camera_candidates(source)


# Shared dashboard refresh controller

import time

DASHBOARD_REFRESH_SECONDS = 300


def cameras_due(
    camera_ids,
    last_attempt,
    now,
    interval=DASHBOARD_REFRESH_SECONDS
):

    return [
        camera_id
        for camera_id in camera_ids
        if camera_id not in last_attempt
        or now - last_attempt[camera_id] >= interval
    ]


def render_refreshable_dashboard(
    role,
    source,
    engine,
    project_dir
):

    if source == "video":
        from src.video_dashboard_ui import render_recorded_video_dashboard
        render_recorded_video_dashboard(role, project_dir)
        return

    from src.online_camera_ui import (
        initialize_state,
        update_camera
    )

    camera_ids = (
        ["Cam3", "Cam4"]
        if source == "both"
        else [source]
    )

    permission = st.checkbox(
        "I have authorization to access these cameras",
        key=f"{role}_dashboard_permission"
    )

    automatic = st.toggle(
        "Automatic refresh every 5 minutes",
        value=False,
        disabled=not permission,
        key=f"{role}_dashboard_auto_refresh"
    )

    enabled = permission and automatic

    @st.fragment(
        run_every=300 if enabled else None
    )
    def dashboard_fragment():

        manual = st.button(
            "Refresh camera results",
            type="primary",
            disabled=not permission,
            key=f"{role}_dashboard_refresh"
        )

        if permission and (manual or enabled):

            state = initialize_state(
                engine,
                project_dir
            )

            due = cameras_due(
                camera_ids,
                state["last_attempt"],
                time.time()
            )

            if manual and not due:

                st.info(
                    "Recently requested. Please wait "
                    "until the five-minute interval "
                    "has elapsed."
                )

            for camera_id in due:

                with st.spinner(
                    f"Updating {camera_id}..."
                ):

                    success = update_camera(
                        state,
                        camera_id
                    )

                if not success:

                    st.warning(
                        f"{camera_id}: "
                        "Camera update failed."
                    )

        online = st.session_state.get(
            "online_cctv_v1", {}
        )

        for camera_id in camera_ids:

            error = online.get(
                "errors", {}
            ).get(camera_id)

            if error:

                st.warning(
                    f"{camera_id}: "
                    "Latest camera request failed."
                )

            last_success = online.get(
                "last_success", {}
            ).get(camera_id)

            last_changed = online.get(
                "last_changed", {}
            ).get(camera_id)

            if last_success:

                st.caption(
                    f"{camera_id} last successful "
                    f"request: {last_success}"
                )

            if last_changed:

                st.caption(
                    f"{camera_id} last detected "
                    f"image change: {last_changed}"
                )

            output = online.get(
                "outputs", {}
            ).get(camera_id)

            if output is not None and not error:

                changed = output.get(
                    "snapshot_updated"
                )

                if changed is False:

                    st.caption(
                        f"{camera_id}: Camera image "
                        "unchanged since previous request."
                    )

        render_camera_dashboard(role, source)

        if role == "admin":
            from src.live_analytics import render_live_history
            render_live_history(st.session_state, source)
            from src.live_analytics import render_request_history
            render_request_history(st.session_state, source)

    dashboard_fragment()
