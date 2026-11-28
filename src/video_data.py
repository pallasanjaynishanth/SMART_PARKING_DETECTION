
from pathlib import Path
import hashlib
import json
import cv2
import numpy as np
import pandas as pd

STATUS_MAP = {
    0: "Available",
    1: "Occupied",
    -1: "Uncertain"
}

COLORS = {
    "Available": (0, 200, 0),
    "Occupied": (0, 0, 220),
    "Uncertain": (0, 190, 255)
}


def file_hash(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


class RecordedVideoData:

    def __init__(self, project_dir):

        self.root = Path(project_dir)

        folder = (
            self.root / "results/video_recovery"
        )

        self.metadata = json.loads(
            (folder / "video_recovery_metadata.json")
            .read_text(encoding="utf-8")
        )

        self.layout = json.loads(
            (folder / "video_layout.json")
            .read_text(encoding="utf-8")
        )

        self.slots = pd.read_csv(
            folder / "video_slot_predictions.csv",
            dtype={"slot_id": str}
        )

        self.frames = pd.read_csv(
            folder / "video_frame_summary.csv"
        )

        self.video = (
            self.root / "videos/parking_demo.mp4"
        )

        self.polygons = {
            str(row["slot_id"]): np.rint(
                row["polygon"]
            ).astype(np.int32)
            for row in self.layout["parking_spaces"]
        }

        self.validate()


    def validate(self):

        if self.metadata["historical_only"] is not True:
            raise ValueError("Historical data required")

        if file_hash(self.video) != self.metadata["video_sha256"]:
            raise ValueError("Original video hash mismatch")

        if len(self.slots) != 6000:
            raise ValueError("Invalid prediction count")

        if len(self.frames) != 60:
            raise ValueError("Invalid frame count")

        if len(self.polygons) != 100:
            raise ValueError("Invalid parking layout")

        if len(self.layout["parking_spaces"]) != 100:
            raise ValueError("Duplicate layout identifiers")

        if self.slots.isna().any().any():
            raise ValueError("Missing prediction values")

        if self.frames.isna().any().any():
            raise ValueError("Missing frame summary values")

        if self.slots.duplicated(
            ["frame", "slot_id"]
        ).any():
            raise ValueError("Duplicate parking predictions")

        if set(self.frames["frame"]) != set(range(60)):
            raise ValueError("Invalid frame sequence")

        if not self.frames["frame"].is_unique:
            raise ValueError("Duplicate frame summaries")

        if set(self.slots["frame"]) != set(range(60)):
            raise ValueError("Invalid slot frame sequence")

        if not self.slots["prediction"].map(
            STATUS_MAP
        ).eq(self.slots["status"]).all():
            raise ValueError("Invalid prediction status")

        if not np.allclose(
            self.frames["video_time_seconds"],
            self.frames["frame"] / 2
        ):
            raise ValueError("Invalid frame timestamps")

        if not np.allclose(
            self.slots["video_time_seconds"],
            self.slots["frame"] / 2
        ):
            raise ValueError("Invalid slot timestamps")

        for polygon in self.polygons.values():

            if (
                len(polygon) < 3
                or cv2.contourArea(polygon) <= 0
                or (polygon[:, 0] < 0).any()
                or (polygon[:, 0] >= 1280).any()
                or (polygon[:, 1] < 0).any()
                or (polygon[:, 1] >= 720).any()
            ):
                raise ValueError("Invalid parking polygon")

        for frame_id, group in self.slots.groupby("frame"):

            if (
                len(group) != 100
                or set(group["slot_id"]) != set(self.polygons)
            ):
                raise ValueError("Incomplete parking slots")

            summary = self.frames.loc[
                self.frames["frame"] == frame_id
            ].iloc[0]

            for status in COLORS:

                count = int(
                    group["status"].eq(status).sum()
                )

                if count != summary[status.lower()]:
                    raise ValueError("Frame summary mismatch")

            if summary["total_slots"] != 100:
                raise ValueError("Invalid parking total")

            if not np.isclose(
                summary["occupancy_rate"],
                summary["occupied"]
            ):
                raise ValueError("Invalid occupancy rate")

            if not np.isclose(
                summary["availability_rate"],
                summary["available"]
            ):
                raise ValueError("Invalid availability rate")

        return True


    def read_frame(self, frame_id):

        if (
            isinstance(frame_id, bool)
            or not isinstance(frame_id, (int, np.integer))
            or not 0 <= frame_id < 60
        ):
            raise ValueError("Invalid frame ID")

        capture = cv2.VideoCapture(str(self.video))

        try:

            if not capture.isOpened():
                raise RuntimeError("Video unavailable")

            capture.set(
                cv2.CAP_PROP_POS_FRAMES,
                int(frame_id)
            )

            success, image = capture.read()

            if not success or image is None:
                raise RuntimeError("Unable to read frame")

            if image.shape[:2] != (720, 1280):
                raise ValueError("Unexpected frame resolution")

            return image

        finally:

            capture.release()


    def get_frame(self, frame_id):

        original = self.read_frame(frame_id)

        image = original.copy()

        rows = self.slots.loc[
            self.slots["frame"] == frame_id
        ]

        frame = self.frames.loc[
            self.frames["frame"] == frame_id
        ].iloc[0]

        results = []

        for row in rows.itertuples(index=False):

            polygon = self.polygons[row.slot_id]

            center = polygon.mean(
                axis=0
            ).astype(int)

            color = COLORS[row.status]

            cv2.polylines(
                image,
                [polygon],
                True,
                color,
                2
            )

            cv2.putText(
                image,
                row.slot_id,
                tuple(center),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                color,
                1,
                cv2.LINE_AA
            )

            results.append({
                "slot_id": row.slot_id,
                "status": row.status,
                "prediction": int(row.prediction),
                "polygon": polygon.copy(),
                "center": center.tolist()
            })

        summary = {
            "total_slots": 100,
            "available_count": int(frame["available"]),
            "occupied_count": int(frame["occupied"]),
            "uncertain_count": int(frame["uncertain"]),
            "occupancy_rate": float(frame["occupancy_rate"]),
            "availability_rate": float(frame["availability_rate"])
        }

        return {
            "source": "recorded_video",
            "historical_only": True,
            "frame": int(frame_id),
            "video_time_seconds": float(
                frame["video_time_seconds"]
            ),
            "summary": summary,
            "results": results,
            "image": image,
            "original_image": original,
            "recommendations": [],
            "navigation_enabled": False
        }


    def get_history(self):

        return self.frames.sort_values(
            "frame"
        ).copy()
