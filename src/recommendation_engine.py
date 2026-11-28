
import math
from datetime import datetime, timezone

MAX_CAMERA_AGE_SECONDS = 600

VALID_SOURCES = {
    "image",
    "Cam3",
    "Cam4",
    "both",
    "video"
}


def normalize_slot_id(value):

    if value is None:
        raise ValueError("Missing parking slot identifier")

    slot_id = str(value).strip()

    if not slot_id:
        raise ValueError("Empty parking slot identifier")

    return slot_id


def slot_sort_key(value):

    value = str(value)

    if value.isdigit():
        return (0, int(value), value)

    return (1, value.casefold(), value)


def valid_distance(value):

    try:
        distance = float(value)

        if math.isfinite(distance) and distance >= 0:
            return distance

    except (ValueError, TypeError, OverflowError):
        pass

    return None


def available_candidates(results):

    if not isinstance(results, list):
        raise ValueError("Invalid parking results")

    candidates = []
    seen = set()

    for row in results:

        slot_id = normalize_slot_id(row.get("slot_id"))

        if slot_id in seen:
            raise ValueError("Duplicate parking slot identifier")

        seen.add(slot_id)

        status = row.get("status")

        if status not in {
            "Available",
            "Occupied",
            "Uncertain"
        }:
            raise ValueError("Invalid parking status")

        if status == "Available" and row.get("prediction") == 0:

            candidates.append({
                "slot_id": slot_id,
                "status": "Available"
            })

    return sorted(
        candidates,
        key=lambda row: slot_sort_key(row["slot_id"])
    )


def rank_image_spaces(output):

    if not isinstance(output, dict):
        return []

    candidates = available_candidates(
        output.get("results", [])
    )

    allowed = {
        row["slot_id"]
        for row in candidates
    }

    ranked = {}

    for row in output.get("recommendations", []):

        slot_id = normalize_slot_id(row.get("slot_id"))

        if slot_id not in allowed:
            continue

        distance = valid_distance(
            row.get("distance_pixels")
        )

        if distance is None:
            continue

        if slot_id in ranked:

            if distance >= ranked[slot_id]["distance_pixels"]:
                continue

        ranked[slot_id] = {
            "slot_id": slot_id,
            "status": "Available",
            "distance_pixels": distance,
            "source": "image",
            "distance_type": "image_plane_pixels",
            "historical": True
        }

    return sorted(
        ranked.values(),
        key=lambda row: (
            row["distance_pixels"],
            slot_sort_key(row["slot_id"])
        )
    )


def camera_record_age(record, now=None):

    try:

        received = datetime.fromisoformat(
            record["received_at"].replace("Z", "+00:00")
        )

        if received.tzinfo is None:
            return None

        current = now or datetime.now(timezone.utc)

        if current.tzinfo is None:
            return None

        age = (current - received).total_seconds()

        if not math.isfinite(age) or age < 0:
            return None

        return age

    except (
        KeyError,
        TypeError,
        ValueError,
        AttributeError,
        OverflowError
    ):
        return None


def camera_candidates(state, source, now=None):

    if source not in {"Cam3", "Cam4", "both"}:
        raise ValueError("Unsupported camera source")

    camera_ids = (
        ["Cam3", "Cam4"]
        if source == "both"
        else [source]
    )

    registry = state.get("unified_parking_data", {})

    errors = state.get(
        "online_cctv_v1", {}
    ).get("errors", {})

    candidates = []
    excluded = {}
    timestamps = {}

    for camera_id in camera_ids:

        if errors.get(camera_id):
            excluded[camera_id] = "Latest request failed"
            continue

        record = registry.get(camera_id)

        if record is None:
            excluded[camera_id] = "No camera data"
            continue

        if record.get("source") != camera_id:
            excluded[camera_id] = "Source mismatch"
            continue

        age = camera_record_age(record, now)

        if age is None:
            excluded[camera_id] = "Invalid receipt timestamp"
            continue

        if age > MAX_CAMERA_AGE_SECONDS:
            excluded[camera_id] = "Outdated result"
            continue

        try:

            rows = available_candidates(
                record["output"]["results"]
            )

        except (ValueError, KeyError, TypeError):

            excluded[camera_id] = "Invalid parking data"
            continue

        timestamps[camera_id] = record["received_at"]

        for row in rows:

            candidates.append({
                "slot_id": row["slot_id"],
                "camera_id": camera_id,
                "status": "Predicted available",
                "received_at": record["received_at"],
                "experimental": True,
                "verified_recommendation": False
            })

    return {
        "candidates": candidates,
        "excluded": excluded,
        "timestamps": timestamps,
        "recommendations_enabled": False,
        "navigation_enabled": False,
        "capture_freshness_verified": False
    }


def select_candidate(candidates, selected_id):

    selected_id = str(selected_id)

    for row in candidates:

        if str(row["slot_id"]) == selected_id:
            return dict(row)

    return None
