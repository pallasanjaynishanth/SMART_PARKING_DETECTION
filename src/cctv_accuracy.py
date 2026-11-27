
import cv2
import numpy as np
import pandas as pd

from src.parking_engine import backend

from src.live_camera import (
    extract_perspective_crop
)


def prepare_camera_crops(camera, image_bgr):

    if image_bgr is None:

        raise ValueError("Invalid camera image")

    if image_bgr.shape != (
        camera.height,
        camera.width,
        3
    ):

        raise ValueError("Unexpected camera resolution")

    image_rgb = cv2.cvtColor(
        image_bgr,
        cv2.COLOR_BGR2RGB
    )

    crops = []
    slot_ids = []

    for space in camera.parking_spaces:

        slot_id = int(space["slot_id"])

        crop = extract_perspective_crop(
            image_rgb,
            space["polygon"],
            camera.image_size
        )

        if slot_id in camera.rotation_slots:

            crop = cv2.rotate(
                crop,
                cv2.ROTATE_180
            )

        crops.append(crop)
        slot_ids.append(slot_id)

    return np.asarray(crops), slot_ids


def analyze_classifiers(engine, crops):

    crops = np.asarray(crops)

    with engine.lock:

        mobile_probabilities = (
            engine.mobilenet_model.predict(
                crops,
                batch_size=32,
                verbose=0
            ).ravel()
        )

        mobile_predictions = (
            mobile_probabilities >= 0.5
        ).astype(np.int32)

        hog_features = np.asarray([

            backend.extract_hog_features(crop)

            for crop in crops

        ])

        assert hog_features.shape[1] == 1764

        svm_predictions = (
            engine.svm_model.predict(
                hog_features
            ).astype(np.int32)
        )

        original_predictions = (
            engine.predict(crops)
        )

    dual_predictions = np.where(
        mobile_predictions == svm_predictions,
        mobile_predictions,
        -1
    ).astype(np.int32)

    return {
        "mobile_probability":
            mobile_probabilities,

        "mobilenet":
            mobile_predictions,

        "svm":
            svm_predictions,

        "original":
            original_predictions,

        "dual":
            dual_predictions
    }


def confidence_hybrid(
    probabilities,
    svm_predictions,
    threshold=0.9
):

    probabilities = np.asarray(
        probabilities
    )

    svm_predictions = np.asarray(
        svm_predictions
    )

    mobile_predictions = (
        probabilities >= threshold
    ).astype(np.int32)

    predictions = np.where(
        mobile_predictions == svm_predictions,
        mobile_predictions,
        -1
    )

    return predictions.astype(np.int32)


def analyze_camera(camera, image_bgr):

    crops, slot_ids = prepare_camera_crops(
        camera,
        image_bgr
    )

    analysis = analyze_classifiers(
        camera.engine,
        crops
    )

    table = pd.DataFrame({

        "slot_id": slot_ids,

        "mobile_probability":
            analysis["mobile_probability"],

        "mobilenet":
            analysis["mobilenet"],

        "svm":
            analysis["svm"],

        "original":
            analysis["original"],

        "dual":
            analysis["dual"],

        "confidence_090":
            confidence_hybrid(
                analysis["mobile_probability"],
                analysis["svm"],
                threshold=0.90
            )
    })

    return table, crops


def evaluate_predictions(
    actual,
    predicted
):

    actual = np.asarray(actual)
    predicted = np.asarray(predicted)

    if len(actual) != len(predicted):
        raise ValueError("Label count mismatch")

    total = len(actual)

    if total == 0:
        raise ValueError("No evaluation samples")

    accepted = predicted != -1

    correct = np.sum(
        actual == predicted
    )

    uncertain = np.sum(
        predicted == -1
    )

    false_occupied = np.sum(
        (actual == 0) &
        (predicted == 1)
    )

    false_available = np.sum(
        (actual == 1) &
        (predicted == 0)
    )

    available_total = np.sum(actual == 0)
    occupied_total = np.sum(actual == 1)

    return {

        "total": int(total),

        "correct": int(correct),

        "incorrect": int(
            total - correct - uncertain
        ),

        "uncertain": int(uncertain),

        "overall_accuracy": round(
            100 * correct / total, 2
        ),

        "coverage": round(
            100 * np.sum(accepted) / total, 2
        ),

        "accepted_accuracy": round(
            100 * correct / np.sum(accepted), 2
        ) if np.any(accepted) else None,

        "false_occupied":
            int(false_occupied),

        "false_available":
            int(false_available),

        "available_recall": round(
            100 * np.sum(
                (actual == 0) &
                (predicted == 0)
            ) / available_total, 2
        ) if available_total else None,

        "occupied_recall": round(
            100 * np.sum(
                (actual == 1) &
                (predicted == 1)
            ) / occupied_total, 2
        ) if occupied_total else None
    }
