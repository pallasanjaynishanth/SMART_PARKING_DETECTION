
import json
import pandas as pd
import streamlit as st

from src.recommendation_engine import (
    rank_image_spaces,
    camera_candidates,
    select_candidate
)


def render_image_recommendations(output):

    st.divider()
    st.subheader("Intelligent parking recommendations")

    st.caption(
        "Recommendations are based on the analyzed image. "
        "They do not confirm current parking availability."
    )

    if output is None:

        st.info(
            "Analyze a parking image to receive recommendations."
        )
        return

    try:
        ranked = rank_image_spaces(output)

    except (ValueError, TypeError, KeyError):

        st.warning("Parking recommendation data is invalid.")
        return

    if not ranked:

        st.info(
            "No available parking spaces with valid "
            "distance information were found."
        )
        return

    best = ranked[0]

    columns = st.columns(3)

    columns[0].metric(
        "Nearest available space",
        best["slot_id"]
    )

    columns[1].metric(
        "Image distance",
        f"{best['distance_pixels']:.1f} px"
    )

    columns[2].metric(
        "Ranked spaces",
        len(ranked)
    )

    st.caption(
        "Distance is measured in image pixels from the "
        "selected entrance. It is not road distance."
    )

    limit = st.selectbox(
        "Number of alternatives",
        [3, 5, 10, 20],
        index=1,
        key="smart_recommendation_limit"
    )

    table = pd.DataFrame([
        {
            "Rank": index + 1,
            "Parking slot": row["slot_id"],
            "Distance (pixels)": round(
                row["distance_pixels"], 2
            ),
            "Status": row["status"]
        }
        for index, row in enumerate(ranked[:limit])
    ])

    st.dataframe(
        table,
        hide_index=True,
        width="stretch"
    )

    options = [
        row["slot_id"]
        for row in ranked
    ]

    selection_key = "smart_recommended_slot"

    if (
        selection_key in st.session_state
        and st.session_state[selection_key] not in options
    ):
        del st.session_state[selection_key]

    selected = st.selectbox(
        "Inspect recommended parking space",
        options,
        key=selection_key
    )

    chosen = select_candidate(ranked, selected)

    if chosen is not None:

        st.write(
            f"Selected parking space: {chosen['slot_id']}"
        )

        st.caption(
            "Selection is for inspection only. "
            "No parking reservation has been created."
        )

        report = {
            "source": "image",
            "historical_only": True,
            "selected_space": chosen,
            "alternatives": ranked[:limit],
            "reservation_created": False,
            "real_world_route_verified": False
        }

        st.download_button(
            "Download recommendation report",
            json.dumps(report, indent=2),
            file_name="parking_recommendation.json",
            mime="application/json",
            key="smart_recommendation_report"
        )


def render_camera_candidates(source):

    st.divider()
    st.subheader("Available parking candidates")

    st.warning(
        "Experimental camera predictions. "
        "These spaces are not verified recommendations."
    )

    result = camera_candidates(
        st.session_state,
        source
    )

    for camera_id, reason in result["excluded"].items():

        st.warning(f"{camera_id}: {reason}")

    st.caption(
        "Results older than 10 minutes since receipt "
        "are excluded. Receipt time does not establish "
        "the original image capture time."
    )

    candidates = result["candidates"]

    if not candidates:

        st.info(
            "No eligible available parking candidates."
        )
        return

    st.metric(
        "Predicted available candidates",
        len(candidates)
    )

    table = pd.DataFrame([
        {
            "Camera": row["camera_id"],
            "Parking slot": row["slot_id"],
            "Status": row["status"],
            "Received at": row["received_at"]
        }
        for row in candidates
    ])

    st.dataframe(
        table,
        hide_index=True,
        width="stretch"
    )

    options = [
        f"{row['camera_id']} / {row['slot_id']}"
        for row in candidates
    ]

    selection_key = f"smart_camera_candidate_{source}"

    if (
        selection_key in st.session_state
        and st.session_state[selection_key] not in options
    ):
        del st.session_state[selection_key]

    selected = st.selectbox(
        "Inspect predicted available space",
        options,
        key=selection_key
    )

    st.caption(
        f"Selected candidate: {selected}. "
        "Confirm availability at the parking location."
    )

    st.info(
        "Distance ranking and route guidance are disabled "
        "until camera layouts and driving paths are validated."
    )

    st.download_button(
        "Download candidate report",
        json.dumps({
            "source": source,
            "selected_candidate": selected,
            **result
        }, indent=2),
        file_name="experimental_parking_candidates.json",
        mime="application/json",
        key=f"smart_camera_report_{source}"
    )
