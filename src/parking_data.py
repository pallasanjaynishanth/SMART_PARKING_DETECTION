
from datetime import datetime, timezone


SOURCE_LABELS = {
    "image": "Last analyzed image",
    "Cam3": "Live Camera 3",
    "Cam4": "Live Camera 4"
}


def validate_output(output):

    if not isinstance(output, dict):
        return False

    required = {
        "summary",
        "results",
        "image",
        "recommendations"
    }

    if not required.issubset(output):
        return False

    summary = output["summary"]

    keys = [
        "total_slots",
        "available_count",
        "occupied_count",
        "uncertain_count"
    ]

    if not all(key in summary for key in keys):
        return False

    results = output["results"]

    if not isinstance(results, list):
        return False

    counts = {
        "Available": 0,
        "Occupied": 0,
        "Uncertain": 0
    }

    ids = set()

    for result in results:

        slot_id = str(result.get("slot_id", ""))
        status = result.get("status")

        if not slot_id or slot_id in ids:
            return False

        if status not in counts:
            return False

        ids.add(slot_id)
        counts[status] += 1

    return (
        len(results) == summary["total_slots"]
        and counts["Available"] == summary["available_count"]
        and counts["Occupied"] == summary["occupied_count"]
        and counts["Uncertain"] == summary["uncertain_count"]
    )


def publish_output(
    state,
    source,
    output,
    received_at=None
):

    if source not in SOURCE_LABELS:
        raise ValueError("Unsupported parking source")

    if not validate_output(output):
        raise ValueError("Invalid parking detection output")

    timestamp = (
        received_at
        or datetime.now(timezone.utc).isoformat()
    )

    registry = state.setdefault(
        "unified_parking_data", {}
    )

    # Preserve the original detection output.
    shared_output = dict(output)

    if source in ("Cam3", "Cam4"):

        # CCTV recommendations remain disabled
        # until independent validation is sufficient.
        shared_output["recommendations"] = []

    registry[source] = {
        "source": source,
        "label": SOURCE_LABELS[source],
        "received_at": timestamp,
        "output": shared_output,
        "experimental": source != "image"
    }

    return registry[source]


def get_output(state, source):

    registry = state.get(
        "unified_parking_data", {}
    )

    return registry.get(source)


def available_sources(state):

    registry = state.get(
        "unified_parking_data", {}
    )

    return [
        source for source in SOURCE_LABELS
        if source in registry
    ]


def snapshot_age(record):

    timestamp = datetime.fromisoformat(
        record["received_at"]
    )

    if timestamp.tzinfo is None:
        raise ValueError("Timezone is required")

    return max(
        0.0,
        (
            datetime.now(timezone.utc) - timestamp
        ).total_seconds()
    )


def invalidate_source(state, source):

    registry = state.get(
        "unified_parking_data", {}
    )

    registry.pop(source, None)
