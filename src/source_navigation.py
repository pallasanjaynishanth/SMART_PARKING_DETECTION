
import heapq
import math
import json

from pathlib import Path
from itertools import count


DEMO_SOURCE = "demo"

SUPPORTED_SOURCES = {
    "demo",
    "image",
    "Cam3",
    "Cam4",
    "both",
    "video"
}


def euclidean(point_a, point_b):

    return math.dist(point_a, point_b)


def validate_coordinates(point):

    if not isinstance(point, (list, tuple)):
        raise ValueError("Invalid node coordinates")

    if len(point) != 2:
        raise ValueError("Expected two-dimensional coordinates")

    values = tuple(float(value) for value in point)

    if not all(math.isfinite(value) for value in values):
        raise ValueError("Non-finite node coordinates")

    return values


def build_graph(nodes, edges):

    if not isinstance(nodes, dict) or not nodes:
        raise ValueError("Navigation nodes are missing")

    coordinates = {
        str(node): validate_coordinates(point)
        for node, point in nodes.items()
    }

    if len(coordinates) != len(nodes):
        raise ValueError("Duplicate normalized node IDs")

    graph = {
        node: {}
        for node in coordinates
    }

    for edge in edges:

        if not isinstance(edge, (list, tuple)):
            raise ValueError("Invalid navigation edge")

        if len(edge) != 2:
            raise ValueError("Expected two edge endpoints")

        start, end = map(str, edge)

        if start not in graph or end not in graph:
            raise ValueError("Edge references an unknown node")

        if start == end:
            raise ValueError("Self-loop is not allowed")

        distance = euclidean(
            coordinates[start],
            coordinates[end]
        )

        if distance <= 0:
            raise ValueError("Zero-length edge")

        graph[start][end] = distance
        graph[end][start] = distance

    return coordinates, graph


def astar_route(nodes, graph, start, goal):

    if start not in nodes or goal not in nodes:
        raise ValueError("Unknown route endpoint")

    if start == goal:
        return {
            "path": [start],
            "distance": 0.0,
            "reachable": True
        }

    sequence = count()

    queue = [
        (
            euclidean(nodes[start], nodes[goal]),
            next(sequence),
            0.0,
            start
        )
    ]

    distances = {start: 0.0}
    parents = {}

    while queue:

        _, _, current_distance, current = heapq.heappop(
            queue
        )

        if current_distance > distances.get(
            current, float("inf")
        ):
            continue

        if current == goal:

            path = [goal]

            while path[-1] != start:
                path.append(parents[path[-1]])

            path.reverse()

            return {
                "path": path,
                "distance": current_distance,
                "reachable": True
            }

        for neighbor, weight in graph[current].items():

            candidate = current_distance + weight

            if candidate < distances.get(
                neighbor, float("inf")
            ):

                distances[neighbor] = candidate
                parents[neighbor] = current

                estimate = candidate + euclidean(
                    nodes[neighbor],
                    nodes[goal]
                )

                heapq.heappush(
                    queue,
                    (
                        estimate,
                        next(sequence),
                        candidate,
                        neighbor
                    )
                )

    return {
        "path": [],
        "distance": None,
        "reachable": False
    }


def load_demo_map(project_dir):

    path = (
        Path(project_dir)
        / "navigation/navigation_config.json"
    )

    config = json.loads(
        path.read_text(encoding="utf-8")
    )

    nodes, graph = build_graph(
        config["nodes"],
        config["edges"]
    )

    if "Entrance" not in nodes:
        raise ValueError("Demonstration entrance is missing")

    slots = {
        node.removeprefix("Slot_"): node
        for node in nodes
        if node.startswith("Slot_")
    }

    if len(slots) != 8:
        raise ValueError("Expected eight demonstration slots")

    return {
        "source": "demo",
        "nodes": nodes,
        "graph": graph,
        "slots": slots,
        "entrance": "Entrance",
        "distance_unit": "map units",
        "real_world_verified": False,
        "demonstration_only": True
    }


def source_policy(source):

    if source not in SUPPORTED_SOURCES:
        raise ValueError("Unsupported navigation source")

    if source == "demo":

        return {
            "enabled": True,
            "demonstration_only": True,
            "real_world_verified": False,
            "reason": "Eight-slot demonstration map"
        }

    if source == "video":

        reason = (
            "Recorded video is historical and cannot "
            "provide current driving directions."
        )

    elif source == "image":

        reason = (
            "The analyzed image has no matched, "
            "validated driving-path map."
        )

    else:

        reason = (
            "Camera driving lanes, entrances and slot "
            "connections have not been independently validated."
        )

    return {
        "enabled": False,
        "demonstration_only": False,
        "real_world_verified": False,
        "reason": reason
    }


def rank_routes(layout, statuses, start=None):

    if layout.get("source") != "demo":
        raise ValueError("Only the demonstration map is enabled")

    if not layout.get("demonstration_only"):
        raise ValueError("Unverified navigation map")

    nodes = layout["nodes"]
    graph = layout["graph"]
    slots = layout["slots"]

    start = start or layout["entrance"]

    if start not in nodes:
        raise ValueError("Invalid starting node")

    if set(statuses) != set(slots):
        raise ValueError("Parking statuses do not match map")

    ranked = []
    unreachable = []

    for slot_id, status in statuses.items():

        if status not in {
            "Available",
            "Occupied",
            "Uncertain"
        }:
            raise ValueError("Invalid parking status")

        if status != "Available":
            continue

        route = astar_route(
            nodes,
            graph,
            start,
            slots[slot_id]
        )

        if not route["reachable"]:

            unreachable.append(slot_id)
            continue

        ranked.append({
            "slot_id": slot_id,
            "status": "Available",
            "path": route["path"],
            "distance": route["distance"],
            "distance_unit": "map units",
            "demonstration_only": True
        })

    ranked.sort(
        key=lambda row: (
            row["distance"],
            int(row["slot_id"])
            if row["slot_id"].isdigit()
            else float("inf"),
            row["slot_id"]
        )
    )

    return {
        "routes": ranked,
        "unreachable": unreachable,
        "recommended": ranked[0] if ranked else None
    }


def select_route(ranked, slot_id):

    for route in ranked["routes"]:

        if str(route["slot_id"]) == str(slot_id):
            return dict(route)

    return None
