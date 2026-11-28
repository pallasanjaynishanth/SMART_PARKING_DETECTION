
import json
import pandas as pd
import streamlit as st
import plotly.express as px

CAMERAS = ("Cam3", "Cam4")

HISTORY_COLUMNS = [
    "camera",
    "received_at",
    "available",
    "occupied",
    "uncertain",
    "occupancy_rate",
    "snapshot_hash"
]

WINDOWS = {
    "Entire session": None,
    "Last 30 minutes": 30,
    "Last 1 hour": 60,
    "Last 6 hours": 360
}


def selected_cameras(source):

    if source == "both":
        return list(CAMERAS)

    if source in CAMERAS:
        return [source]

    raise ValueError("Unsupported camera source")


def prepare_history(history, source):

    cameras = selected_cameras(source)

    frame = pd.DataFrame(
        history,
        columns=HISTORY_COLUMNS
    )

    frame = frame[
        frame["camera"].isin(cameras)
    ].copy()

    frame["received_at"] = pd.to_datetime(
        frame["received_at"],
        utc=True,
        errors="coerce"
    )

    count_columns = [
        "available",
        "occupied",
        "uncertain"
    ]

    for column in count_columns:

        frame[column] = pd.to_numeric(
            frame[column],
            errors="coerce"
        )

    frame = frame.dropna(
        subset=[
            "received_at",
            "snapshot_hash"
        ] + count_columns
    )

    valid = (
        frame[count_columns].ge(0).all(axis=1)
        & frame[count_columns].le(13).all(axis=1)
        & frame[count_columns].mod(1).eq(0).all(axis=1)
    )

    frame = frame[valid].copy()

    frame["total_spaces"] = frame[
        count_columns
    ].sum(axis=1)

    frame = frame[
        frame["total_spaces"] == 13
    ].copy()

    frame = frame[
        frame["snapshot_hash"].astype(str)
        .str.strip().ne("")
    ].copy()

    frame["occupancy_rate"] = (
        frame["occupied"]
        / frame["total_spaces"] * 100
    ).round(2)

    frame["availability_rate"] = (
        frame["available"]
        / frame["total_spaces"] * 100
    ).round(2)

    frame = frame.drop_duplicates(
        subset=[
            "camera",
            "received_at",
            "snapshot_hash"
        ]
    )

    return frame.sort_values(
        "received_at"
    ).reset_index(drop=True)


def filter_history(frame, minutes=None, now=None):

    if minutes is None:
        return frame.copy()

    if now is None:
        now = pd.Timestamp.now(tz="UTC")

    now = pd.Timestamp(now)

    if now.tzinfo is None:
        raise ValueError("Timezone required")

    cutoff = now - pd.Timedelta(
        minutes=minutes
    )

    return frame[
        (frame["received_at"] >= cutoff)
        & (frame["received_at"] <= now)
    ].copy()


def summarize_history(frame):

    rows = []

    for camera, group in frame.groupby("camera"):

        peak_index = group[
            "occupancy_rate"
        ].idxmax()

        rows.append({
            "Camera": camera,
            "Observations": int(len(group)),
            "Average observed occupancy (%)": round(
                float(group["occupancy_rate"].mean()),
                2
            ),
            "Peak observed occupancy (%)": round(
                float(group["occupancy_rate"].max()),
                2
            ),
            "Peak observation received (UTC)": (
                group.loc[
                    peak_index,
                    "received_at"
                ].isoformat()
            ),
            "Average available spaces": round(
                float(group["available"].mean()),
                2
            )
        })

    return rows


def congestion_status(summary):

    total = summary["total_slots"]

    if total <= 0:
        return "Unavailable"

    available = summary["available_count"]
    occupied = summary["occupied_count"]
    uncertain = summary["uncertain_count"]

    if occupied == total:
        return "Fully occupied"

    if available == 0:
        return "No spaces classified available"

    if uncertain > 0:

        lower = occupied / total * 100
        upper = (
            occupied + uncertain
        ) / total * 100

        def band(rate):

            if rate < 50:
                return "Low"

            if rate < 80:
                return "Moderate"

            return "High"

        if band(lower) != band(upper):
            return "Uncertain congestion level"

    rate = occupied / total * 100

    if rate < 50:
        return "Low congestion"

    if rate < 80:
        return "Moderate congestion"

    return "High congestion"


def render_congestion(summary, missing, stale):

    st.subheader("Parking demand")

    if missing or stale:

        st.warning(
            "Current congestion cannot be reliably "
            "assessed from incomplete or older results."
        )

        return

    st.markdown(
        "**" + congestion_status(summary) + "**"
    )

    st.caption(
        "Experimental estimate based on the latest "
        "received classifications. Not a reservation "
        "or guarantee of parking availability."
    )


def render_live_history(state, source):

    st.divider()

    st.subheader("Live occupancy history")

    st.caption(
        "Session-based observations from changed "
        "camera snapshots. Times represent receipt "
        "times in UTC, not verified capture times."
    )

    online = state.get(
        "online_cctv_v1", {}
    )

    history = online.get("history", [])

    frame = prepare_history(
        history,
        source
    )

    window = st.selectbox(
        "Observation period",
        list(WINDOWS),
        key="admin_live_history_window"
    )

    frame = filter_history(
        frame,
        WINDOWS[window]
    )

    if frame.empty:

        st.info(
            "No valid camera observations for "
            "the selected period. Fetch camera "
            "snapshots to collect history."
        )

        return

    comparison = summarize_history(frame)

    left, right = st.columns(2)

    with left:

        st.metric(
            "Recorded observations",
            len(frame)
        )

    with right:

        st.metric(
            "Cameras with observations",
            frame["camera"].nunique()
        )

    st.markdown("**Camera occupancy trends**")

    fig = px.line(
        frame,
        x="received_at",
        y="occupancy_rate",
        color="camera",
        markers=True,
        labels={
            "received_at": "Received time (UTC)",
            "occupancy_rate": "Observed occupancy (%)",
            "camera": "Camera"
        },
        color_discrete_map={
            "Cam3": "#047857",
            "Cam4": "#2563EB"
        },
        template="plotly_white"
    )

    fig.update_yaxes(range=[0, 100])

    fig.update_layout(
        height=340,
        margin=dict(l=10, r=10, t=20, b=10)
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="admin_live_occupancy_trend"
    )

    st.markdown("**Camera comparison**")

    st.dataframe(
        pd.DataFrame(comparison),
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Averages are observation averages, not "
        "time-weighted averages. Camera observations "
        "are not assumed to be simultaneous. Peaks "
        "are observed values, not future predictions."
    )

    export = frame.drop(
        columns=["snapshot_hash"]
    ).copy()

    export["received_at"] = export[
        "received_at"
    ].map(lambda value: value.isoformat())

    st.markdown("**Historical observations**")

    st.dataframe(
        export,
        hide_index=True,
        width="stretch"
    )

    export["experimental"] = True

    report = {
        "source": source,
        "period": window,
        "experimental": True,
        "storage": "session",
        "timestamp_type": "receipt_utc",
        "statistics_type": "observation_based",
        "comparison": comparison,
        "observations": export.to_dict("records")
    }

    left, right = st.columns(2)

    with left:

        st.download_button(
            "Download history CSV",
            data=export.to_csv(index=False),
            file_name="smartpark_live_history.csv",
            mime="text/csv",
            key="admin_live_history_csv"
        )

    with right:

        st.download_button(
            "Download history JSON",
            data=json.dumps(report, indent=4),
            file_name="smartpark_live_history.json",
            mime="application/json",
            key="admin_live_history_json"
        )


def render_request_history(state, source):

    from src.camera_events import select_events

    st.divider()
    st.subheader("Camera request history")

    st.caption(
        "Request events recorded during this session. "
        "These events do not establish camera capture time."
    )

    online = state.get("online_cctv_v1", {})

    events = select_events(
        online,
        selected_cameras(source)
    )

    if not events:

        st.info(
            "No camera request events recorded yet."
        )

        return

    frame = pd.DataFrame(events)

    failures = int(
        (frame["event"] == "failed").sum()
    )

    recoveries = int(
        (frame["event"] == "recovered").sum()
    )

    left, middle, right = st.columns(3)

    with left:
        st.metric("Recorded requests", len(frame))

    with middle:
        st.metric("Failed requests", failures)

    with right:
        st.metric("Recovery events", recoveries)

    event_filter = st.selectbox(
        "Request event type",
        [
            "All",
            "updated",
            "unchanged",
            "failed",
            "recovered"
        ],
        key="admin_camera_event_filter"
    )

    if event_filter != "All":

        frame = frame[
            frame["event"] == event_filter
        ]

    frame = frame.sort_values(
        "recorded_at",
        ascending=False
    )

    st.dataframe(
        frame,
        hide_index=True,
        width="stretch"
    )

    st.download_button(
        "Download request history",
        data=frame.to_csv(index=False),
        file_name="camera_request_history.csv",
        mime="text/csv",
        key="admin_camera_request_history_csv"
    )
