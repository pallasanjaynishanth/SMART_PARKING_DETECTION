
import base64
import hashlib
import json
import time
from pathlib import Path
from datetime import datetime, timezone

import cv2
import numpy as np
import requests

from bs4 import BeautifulSoup


STATUS_LABELS = {
    0: "Available",
    1: "Occupied",
    -1: "Uncertain"
}


def fetch_camera_frame(url):

    response = requests.get(
        url,
        timeout=(10, 60)
    )

    response.raise_for_status()

    content_type = response.headers.get(
        "Content-Type", ""
    ).lower()

    if content_type.startswith("image/"):

        image_bytes = response.content

    else:

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        img = soup.find(
            "img",
            src=lambda s: s and
            s.startswith("data:image/")
        )

        if img is None:
            raise ValueError(
                "Embedded camera image not found"
            )

        header, encoded = img["src"].split(",", 1)

        if ";base64" not in header:
            raise ValueError(
                "Unsupported image encoding"
            )

        image_bytes = base64.b64decode(
            encoded,
            validate=True
        )

    frame = cv2.imdecode(
        np.frombuffer(
            image_bytes,
            dtype=np.uint8
        ),
        cv2.IMREAD_COLOR
    )

    if frame is None:
        raise ValueError("Image decoding failed")

    return frame


def extract_perspective_crop(
    image_rgb,
    polygon,
    image_size=128
):

    source = np.asarray(
        polygon,
        dtype=np.float32
    )

    if source.shape != (4, 2):
        raise ValueError(
            "Expected four polygon points"
        )

    destination = np.array([
        [0, 0],
        [image_size - 1, 0],
        [image_size - 1, image_size - 1],
        [0, image_size - 1]
    ], dtype=np.float32)

    matrix = cv2.getPerspectiveTransform(
        source,
        destination
    )

    return cv2.warpPerspective(
        image_rgb,
        matrix,
        (image_size, image_size),
        flags=cv2.INTER_LINEAR
    )


class LiveCameraEngine:

    def __init__(self, engine, project_dir, camera_id="Cam4"):

        self.engine = engine

        self.project_dir = Path(project_dir)

        camera_id = str(camera_id).strip().lower()

        if camera_id not in {"cam3", "cam4"}:
            raise ValueError("Unsupported camera ID")

        self.camera_id = camera_id

        config_path = (
            self.project_dir /
            "live_cameras/config" /
            f"camera{camera_id[-1]}_config.json"
        )

        with open(config_path, "r") as file:
            self.config = json.load(file)

        self.camera_name = self.config["camera_name"]

        self.width = self.config["resolution"]["width"]
        self.height = self.config["resolution"]["height"]

        self.image_size = self.config[
            "preprocessing"
        ]["image_size"]

        self.rotation_slots = set(
            self.config["preprocessing"][
                "rotation_slots"
            ]
        )

        self.layout_path = (
            self.project_dir /
            self.config["layout_path"]
        )

        self.parking_spaces = self.engine.read_layout(
            self.layout_path
        )

        if len(self.parking_spaces) != self.config[
            "total_slots"
        ]:
            raise ValueError("Parking layout mismatch")

        self.last_hash = None


    def detect(self, image_bgr):

        start = time.perf_counter()

        if image_bgr is None:
            raise ValueError("Invalid camera image")

        if image_bgr.shape != (
            self.height, self.width, 3
        ):
            raise ValueError(
                "Unexpected camera resolution"
            )

        image_rgb = cv2.cvtColor(
            image_bgr,
            cv2.COLOR_BGR2RGB
        )

        crops = []

        for space in self.parking_spaces:

            crop = extract_perspective_crop(
                image_rgb,
                space["polygon"],
                self.image_size
            )

            if int(space["slot_id"]) in self.rotation_slots:

                crop = cv2.rotate(
                    crop,
                    cv2.ROTATE_180
                )

            crops.append(crop)

        predictions = self.engine.predict(
            np.asarray(crops)
        )

        if len(predictions) != len(self.parking_spaces):
            raise ValueError("Prediction count mismatch")

        results = []

        for space, prediction in zip(
            self.parking_spaces,
            predictions
        ):

            prediction = int(prediction)

            results.append({
                "slot_id": space["slot_id"],
                "polygon": space["polygon"],
                "prediction": prediction,
                "status": STATUS_LABELS[prediction]
            })

        summary = self.engine.summarize(results)

        output, counts = self.engine.visualize(
            image_bgr,
            results
        )

        return {
            "camera_name": self.camera_name,
            "image": output,
            "original_image": image_bgr.copy(),
            "results": results,
            "summary": summary,
            "recommendations": [],
            "processing_time": round(
                time.perf_counter() - start, 3
            ),
            "validation_status": "experimental"
        }


    def process_snapshot(self, frame):

        digest = hashlib.sha256(
            frame.tobytes()
        ).hexdigest()

        updated = (
            digest != self.last_hash
        )

        output = self.detect(frame)

        output["snapshot_updated"] = updated

        output["snapshot_hash"] = digest

        output["processed_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        self.last_hash = digest

        return output


    def fetch_and_detect(self, url):

        start = time.perf_counter()

        frame = fetch_camera_frame(url)

        received_at = datetime.now(
            timezone.utc
        ).isoformat()

        response_time = (
            time.perf_counter() - start
        )

        output = self.process_snapshot(frame)

        output["received_at"] = received_at

        output["response_time"] = round(
            response_time, 3
        )

        return output
