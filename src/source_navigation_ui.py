
import json

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from src.source_navigation import (
    load_demo_map,
    source_policy,
    rank_routes,
    select_route
)

from src.recommendation_engine import (
    available_candidates,
    camera_candidates
)


SOURCE_LABELS = {
    "demo": "Eight-slot demonstration",
    "image": "Latest analyzed image",
    "Cam3": "Live Camera 3",
    "Cam4": "Live Camera 4",
    "both": "Both live cameras",
    "video": "Recorded video"
}


STATUS_COLORS = {
    "Available": "#047857",
    "Occupied": "#B91C1C",
    "Uncertain": "#B45309"
}


def open_navigation(source):

    if source not in SOURCE_LABELS:
        source = "demo"

    st.session_state["requested_navigation_source"] = source
    st.session_state["requested_page"] = "Smart Navigation"


def render_navigation_link():

    source = st.session_state.get(
        "driver_parking_source",
        "image"
    )

    st.divider()

    st.button(
        "Open parking navigation",
        key="driver_source_navigation_link",
        on_click=open_navigation,
        args=(source,)
    )

    st.caption(
        "Navigation availability depends on the selected "
        "parking source and its validated map."
    )


def draw_navigation_map(layout, statuses, selected=None):

    nodes = layout["nodes"]
    graph = layout["graph"]

    figure, axis = plt.subplots(
        figsize=(11, 5.5)
    )

    figure.patch.set_facecolor("#FFFFFF")
    axis.set_facecolor("#FFFFFF")

    drawn = set()

    for start, neighbors in graph.items():

        for end in neighbors:

            edge = tuple(sorted((start, end)))

            if edge in drawn:
                continue

            drawn.add(edge)

            x1, y1 = nodes[start]
            x2, y2 = nodes[end]

            axis.plot(
                [x1, x2],
                [y1, y2],
                color="#CBD5E1",
                linewidth=9,
                solid_capstyle="round",
                zorder=1
            )

    for slot_id, node in layout["slots"].items():

        x, y = nodes[node]

        axis.scatter(
            x,
            y,
            s=1600,
            marker="s",
            color=STATUS_COLORS[statuses[slot_id]],
            edgecolor="#FFFFFF",
            linewidth=2,
            zorder=3
        )

        axis.text(
            x,
            y,
            f"P{slot_id}",
            ha="center",
            va="center",
            color="#FFFFFF",
            fontsize=10,
            fontweight="bold",
            zorder=5
        )

    for node, (x, y) in nodes.items():

        if node.startswith("Slot_"):
            continue

        axis.scatter(
            x,
            y,
            s=85,
            color="#64748B",
            zorder=2
        )

        axis.annotate(
            node,
            (x, y),
            xytext=(0, -17),
            textcoords="offset points",
            ha="center",
            color="#334155",
            fontsize=9
        )

    if selected:

        route = selected["path"]

        for start, end in zip(route, route[1:]):

            x1, y1 = nodes[start]
            x2, y2 = nodes[end]

            axis.annotate(
                "",
                xy=(x2, y2),
                xytext=(x1, y1),
                arrowprops={
                    "arrowstyle": "-|>",
                    "color": "#047857",
                    "linewidth": 3.5,
                    "shrinkA": 5,
                    "shrinkB": 5
                },
                zorder=4
            )

        x, y = nodes[route[-1]]

        axis.scatter(
            x,
            y,
            s=2200,
            marker="s",
            facecolors="none",
            edgecolors="#102D24",
            linewidth=2.5,
            zorder=6
        )

    axis.set_aspect("equal")
    axis.margins(x=0.16, y=0.30)
    axis.invert_yaxis()
    axis.axis("off")

    figure.tight_layout()

    return figure


def render_unmapped_source(source):

    policy = source_policy(source)

    st.warning(policy["reason"])

    if source == "video":

        st.info(
            "Use Video Monitoring or the recorded-video "
            "Driver Dashboard for historical inspection."
        )

        return

    if source == "image":

        output = st.session_state.get("parking_output")

        if output is None:

            st.info("Analyze a parking image first.")
            return

        try:

            candidates = available_candidates(
                output["results"]
            )

        except (ValueError, TypeError, KeyError):

            st.error("Invalid parking detection data.")
            return

        st.caption(
            "Available spaces classified in the analyzed "
            "image. Current availability is not verified."
        )

    else:

        result = camera_candidates(
            st.session_state,
            source
        )

        candidates = result["candidates"]

        for camera_id, reason in result["excluded"].items():

            st.warning(f"{camera_id}: {reason}")

        st.caption(
            "Experimental camera candidates only. "
            "Receipt time does not establish capture time."
        )

    st.metric(
        "Available candidates",
        len(candidates)
    )

    if candidates:

        st.dataframe(
            pd.DataFrame(candidates),
            hide_index=True,
            width="stretch"
        )

    else:

        st.info("No eligible parking candidates.")

    st.info(
        "A* route calculation is disabled for this source "
        "until its driving-path map is validated."
    )


def set_demo_statuses(status):

    for slot_id in range(1, 9):

        st.session_state[
            f"source_nav_status_{slot_id}"
        ] = status


def reset_demo_statuses():

    for slot_id in range(1, 9):

        status = "Occupied"

        if slot_id in {3, 8}:
            status = "Available"

        elif slot_id == 6:
            status = "Uncertain"

        st.session_state[
            f"source_nav_status_{slot_id}"
        ] = status


def render_demo_navigation(project_dir):

    try:

        layout = load_demo_map(project_dir)

    except Exception as error:

        st.error(
            f"Unable to load demonstration map: {error}"
        )
        return

    st.warning(
        "Simulation only. This map does not represent "
        "the live CCTV parking lot or a real driving route."
    )

    st.subheader("Parking conditions")

    controls = st.columns(3)

    controls[0].button(
        "Reset demonstration",
        key="source_nav_reset",
        on_click=reset_demo_statuses
    )

    controls[1].button(
        "All available",
        key="source_nav_all_available",
        on_click=set_demo_statuses,
        args=("Available",)
    )

    controls[2].button(
        "All occupied",
        key="source_nav_all_occupied",
        on_click=set_demo_statuses,
        args=("Occupied",)
    )

    defaults = {
        "1": "Occupied",
        "2": "Occupied",
        "3": "Available",
        "4": "Occupied",
        "5": "Occupied",
        "6": "Uncertain",
        "7": "Occupied",
        "8": "Available"
    }

    options = [
        "Available",
        "Occupied",
        "Uncertain"
    ]

    statuses = {}

    columns = st.columns(4)

    for index, slot_id in enumerate(
        sorted(layout["slots"], key=int)
    ):

        with columns[index % 4]:

            statuses[slot_id] = st.selectbox(
                f"Parking space P{slot_id}",
                options,
                index=(0 if (f"source_nav_status_{slot_id}") in st.session_state else (options.index(defaults[slot_id]))),
                key=f"source_nav_status_{slot_id}"
            )

    available = sum(
        status == "Available"
        for status in statuses.values()
    )

    occupied = sum(
        status == "Occupied"
        for status in statuses.values()
    )

    uncertain = sum(
        status == "Uncertain"
        for status in statuses.values()
    )

    metrics = st.columns(3)

    metrics[0].metric("Available", available)
    metrics[1].metric("Occupied", occupied)
    metrics[2].metric("Uncertain", uncertain)

    st.subheader("A* route calculation")

    starting_nodes = [
        node for node in layout["nodes"]
        if not node.startswith("Slot_")
    ]

    starting_nodes.sort(
        key=lambda node: (node != "Entrance", node)
    )

    start = st.selectbox(
        "Starting location",
        starting_nodes,
        key="source_nav_start"
    )

    ranked = rank_routes(
        layout,
        statuses,
        start
    )

    mode = st.radio(
        "Destination selection",
        [
            "Automatic nearest reachable space",
            "Manual destination"
        ],
        horizontal=True,
        key="source_nav_mode"
    )

    selected = None

    if ranked["routes"]:

        if mode == "Automatic nearest reachable space":

            selected = ranked["recommended"]

        else:

            destinations = [
                route["slot_id"]
                for route in ranked["routes"]
            ]

            key = "source_nav_destination"

            if (
                key in st.session_state
                and st.session_state[key] not in destinations
            ):
                del st.session_state[key]

            destination = st.selectbox(
                "Select available destination",
                destinations,
                format_func=lambda value: f"P{value}",
                key=key
            )

            selected = select_route(
                ranked,
                destination
            )

    else:

        st.info(
            "No available and reachable parking space."
        )

    if ranked["unreachable"]:

        st.warning(
            "Unreachable available spaces: "
            + ", ".join(ranked["unreachable"])
        )

    st.subheader("Parking navigation map")

    figure = draw_navigation_map(
        layout,
        statuses,
        selected
    )

    try:

        st.pyplot(
            figure,
            width="stretch"
        )

    finally:

        plt.close(figure)

    st.caption(
        "Green: available | Red: occupied | "
        "Amber: uncertain | Green arrows: selected route"
    )

    if selected:

        route_metrics = st.columns(3)

        route_metrics[0].metric(
            "Destination",
            f"P{selected['slot_id']}"
        )

        route_metrics[1].metric(
            "Route distance",
            f"{selected['distance']:.1f} units"
        )

        route_metrics[2].metric(
            "Route segments",
            len(selected["path"]) - 1
        )

        st.write(
            "Route: " + " → ".join(selected["path"])
        )

        st.caption(
            "Distances are demonstration map units, "
            "not meters or real-world road distances."
        )

    st.subheader("Alternative parking destinations")

    if ranked["routes"]:

        table = pd.DataFrame([
            {
                "Rank": index + 1,
                "Parking space": f"P{route['slot_id']}",
                "Distance (map units)": round(
                    route["distance"], 2
                ),
                "Route": " → ".join(route["path"])
            }
            for index, route in enumerate(
                ranked["routes"]
            )
        ])

        st.dataframe(
            table,
            hide_index=True,
            width="stretch"
        )

    else:

        st.info("No alternative destinations available.")

    report = {
        "source": "demo",
        "algorithm": "A*",
        "demonstration_only": True,
        "real_world_verified": False,
        "distance_unit": "map units",
        "start": start,
        "parking_statuses": statuses,
        "selected_route": selected,
        "alternative_destinations": ranked["routes"],
        "unreachable_spaces": ranked["unreachable"],
        "reservation_created": False
    }

    st.download_button(
        "Download navigation report",
        json.dumps(report, indent=2),
        file_name="smartpark_navigation_demo.json",
        mime="application/json",
        key="source_nav_report"
    )


def render_source_navigation(project_dir):

    st.header("Smart Parking Navigation")

    requested = st.session_state.pop(
        "requested_navigation_source",
        None
    )

    if requested in SOURCE_LABELS:

        st.session_state[
            "source_nav_selector"
        ] = requested

    source = st.selectbox(
        "Navigation data source",
        list(SOURCE_LABELS),
        format_func=lambda value: SOURCE_LABELS[value],
        key="source_nav_selector"
    )

    if source == "demo":

        render_demo_navigation(project_dir)

    else:

        render_unmapped_source(source)
