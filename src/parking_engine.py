
from pathlib import Path

import json
import math
import heapq
import threading
import xml.etree.ElementTree as ET

import cv2
import numpy as np
import joblib
import tensorflow as tf
import matplotlib.pyplot as plt

from matplotlib.patches import Rectangle
from skimage.feature import hog

from . import recovered_functions as backend


PROJECT_DIR = Path(__file__).resolve().parents[1]

MODEL_DIR = PROJECT_DIR / "models"
RESULTS_DIR = PROJECT_DIR / "results"
NAVIGATION_DIR = PROJECT_DIR / "navigation"


class ParkingEngine:

    def __init__(self):

        self.lock = threading.RLock()

        config_path = (
            MODEL_DIR / "final_hybrid_config.json"
        )

        with open(config_path, "r") as file:
            self.config = json.load(file)

        if (
            self.config["image_size"] != 128
            or self.config["mobilenet_threshold"] != 0.5
            or not self.config["selective_svm_verification"]
            or self.config["adaptive_preprocessing"]
        ):
            raise ValueError(
                "Configuration differs from tested backend"
            )

        self.mobilenet_model = tf.keras.models.load_model(
            str(MODEL_DIR / "mobilenetv2_model.keras"),
            compile=False
        )

        self.svm_model = joblib.load(
            MODEL_DIR / "svm_model.joblib"
        )

        if self.svm_model.n_features_in_ != 1764:
            raise ValueError("Invalid SVM feature dimensions")

        # Connect recovered notebook dependencies
        backend.np = np
        backend.cv2 = cv2
        backend.ET = ET
        backend.math = math
        backend.heapq = heapq
        backend.hog = hog
        backend.plt = plt
        backend.Rectangle = Rectangle
        backend.RESULTS_DIR = RESULTS_DIR

        backend.mobilenet_model = self.mobilenet_model
        backend.svm_model = self.svm_model

        with open(
            NAVIGATION_DIR / "navigation_config.json",
            "r"
        ) as file:

            self.navigation_config = json.load(file)

        self.nodes = self.navigation_config["nodes"]
        self.edges = self.navigation_config["edges"]

        self.graph = backend.create_navigation_graph(
            self.nodes,
            self.edges
        )

    def predict(self, images):

        with self.lock:
            return backend.predict_hybrid(images)

    def read_layout(self, xml_path):

        return backend.read_parking_layout(xml_path)

    def detect(self, image_bgr, parking_spaces):

        with self.lock:

            return backend.detect_parking_spaces(
                image_bgr,
                parking_spaces
            )

    def summarize(self, results):

        return backend.get_parking_summary(results)

    def visualize(self, image_bgr, results):

        return backend.visualize_parking_predictions(
            image_bgr,
            results
        )

    def recommend(self, results, entrance):

        return backend.recommend_parking_slot(
            results,
            entrance
        )

    def visualize_recommendation(
        self,
        image_bgr,
        results,
        entrance
    ):

        return backend.visualize_recommendation(
            image_bgr,
            results,
            entrance
        )

    def navigate(self, results):

        return backend.recommend_with_navigation(
            results,
            self.nodes,
            self.graph,
            self.navigation_config["entrance"]
        )

    def process_image(
        self,
        image_bgr,
        xml_path,
        entrance=None
    ):

        parking_spaces = self.read_layout(xml_path)

        if not parking_spaces:
            raise ValueError("No parking spaces in layout")

        results = self.detect(
            image_bgr,
            parking_spaces
        )

        summary = self.summarize(results)

        output, counts = self.visualize(
            image_bgr,
            results
        )

        recommendations = []

        if entrance is not None:

            recommendations = self.recommend(
                results,
                entrance
            )

            output = self.visualize_recommendation(
                image_bgr,
                results,
                entrance
            )

        return {
            "image": output,
            "results": results,
            "summary": summary,
            "recommendations": recommendations
        }
