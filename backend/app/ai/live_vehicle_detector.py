"""
Live vehicle detection for camera-preview frames.

This module receives one JPEG frame, runs YOLO detection, and returns
vehicle bounding boxes for the frontend overlay. It does not modify or
store the original recorded video.
"""

from __future__ import annotations

from functools import lru_cache
from threading import Lock
from typing import Any

import cv2
import numpy as np
from ultralytics import YOLO

from app.core.config import get_settings


TARGET_VEHICLE_CLASSES = {
    "car",
    "truck",
    "bus",
    "motorcycle",
}

MAX_LIVE_FRAME_BYTES = 5 * 1024 * 1024

_model_inference_lock = Lock()


@lru_cache(maxsize=1)
def _load_live_detection_model() -> tuple[YOLO, list[int]]:
    """
    Load and cache one YOLO model for live-preview detection.
    """

    settings = get_settings()
    model = YOLO(settings.AI_MODEL_PATH)

    target_class_ids = [
        class_id
        for class_id, class_name in model.names.items()
        if class_name in TARGET_VEHICLE_CLASSES
    ]

    if not target_class_ids:
        raise RuntimeError(
            "The configured AI model contains no supported vehicle classes."
        )

    return model, target_class_ids


def detect_vehicles_in_jpeg(
    jpeg_bytes: bytes,
) -> dict[str, Any]:
    """
    Detect supported vehicles in one JPEG camera frame.
    """

    if not jpeg_bytes:
        raise ValueError("The live-detection frame is empty.")

    if len(jpeg_bytes) > MAX_LIVE_FRAME_BYTES:
        raise ValueError("The live-detection frame is too large.")

    encoded_frame = np.frombuffer(
        jpeg_bytes,
        dtype=np.uint8,
    )

    frame = cv2.imdecode(
        encoded_frame,
        cv2.IMREAD_COLOR,
    )

    if frame is None:
        raise ValueError(
            "The live-detection frame could not be decoded."
        )

    frame_height, frame_width = frame.shape[:2]

    settings = get_settings()
    model, target_class_ids = _load_live_detection_model()

    with _model_inference_lock:
        prediction_results = model.predict(
            source=frame,
            classes=target_class_ids,
            conf=settings.AI_CONFIDENCE,
            iou=settings.AI_IOU,
            verbose=False,
        )

    detections: list[dict[str, Any]] = []

    if prediction_results:
        boxes = prediction_results[0].boxes

        if boxes is not None and len(boxes) > 0:
            coordinates = boxes.xyxy.cpu().tolist()
            class_ids = boxes.cls.int().cpu().tolist()
            confidence_scores = boxes.conf.cpu().tolist()

            for coordinates_xyxy, class_id, confidence in zip(
                coordinates,
                class_ids,
                confidence_scores,
            ):
                x1, y1, x2, y2 = map(
                    float,
                    coordinates_xyxy,
                )

                detections.append(
                    {
                        "vehicle_class": str(
                            model.names.get(
                                class_id,
                                class_id,
                            )
                        ),
                        "confidence": float(confidence),
                        "x1": x1,
                        "y1": y1,
                        "x2": x2,
                        "y2": y2,
                    }
                )

    return {
        "frame_width": frame_width,
        "frame_height": frame_height,
        "vehicle_count": len(detections),
        "detections": detections,
    }
