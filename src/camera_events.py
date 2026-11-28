
from datetime import datetime, timezone

MAX_EVENTS = 1000
REQUEST_INTERVAL = 300

VALID_EVENTS = {
    "updated",
    "unchanged",
    "failed",
    "recovered"
}


def request_targets(
    selected,
    last_attempt,
    now,
    permission,
    manual,
    automatic
):

    if not permission:
        return []

    if not manual and not automatic:
        return []

    return [
        camera
        for camera in dict.fromkeys(selected)
        if camera not in last_attempt
        or now - last_attempt[camera] >= REQUEST_INTERVAL
    ]


def record_event(
    state,
    camera,
    event,
    received_at=None
):

    if camera not in ("Cam3", "Cam4"):
        raise ValueError("Invalid camera")

    if event not in VALID_EVENTS:
        raise ValueError("Invalid event")

    events = state.setdefault(
        "request_events", []
    )

    events.append({
        "camera": camera,
        "event": event,
        "recorded_at": (
            received_at
            or datetime.now(timezone.utc).isoformat()
        )
    })

    state["request_events"] = events[-MAX_EVENTS:]


def select_events(state, cameras):

    return [
        dict(event)
        for event in state.get("request_events", [])
        if event["camera"] in cameras
    ]
