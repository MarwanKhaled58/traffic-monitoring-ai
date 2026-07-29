"""
Vehicle counting AI processor.

This module uses YOLO + ByteTrack tracking to count vehicles crossing
a user-defined counting line.
"""

from collections import defaultdict
from pathlib import Path
from typing import Any

import cv2
from ultralytics import YOLO

from app.ai.line_crossing import Point, crossed_counting_line
from app.core.config import get_settings
from app.models.counting_line import CountingLine


TARGET_CLASS_NAMES = {
    "car",
    "truck",
    "bus",
    "motorcycle",
}


def _get_target_class_ids(model: YOLO) -> list[int]:
    names = model.names

    return [
        class_id
        for class_id, class_name in names.items()
        if class_name in TARGET_CLASS_NAMES
    ]


def process_video_segment_with_ai(
    video_path: str,
    counting_line: CountingLine,
) -> dict[str, Any]:
    settings = get_settings()

    video_file = Path(video_path)

    if not video_file.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    model = YOLO(settings.AI_MODEL_PATH)
    target_class_ids = _get_target_class_ids(model)

    video_capture = cv2.VideoCapture(str(video_file))

    if not video_capture.isOpened():
        raise RuntimeError("Could not open video file for AI processing.")

    actual_frame_width = int(
        video_capture.get(cv2.CAP_PROP_FRAME_WIDTH)
    )
    actual_frame_height = int(
        video_capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
    )

    if actual_frame_width <= 0 or actual_frame_height <= 0:
        video_capture.release()

        raise RuntimeError(
            "Could not determine the actual video frame dimensions."
        )

    if counting_line.frame_width <= 0 or counting_line.frame_height <= 0:
        video_capture.release()

        raise RuntimeError(
            "Stored counting-line frame dimensions are invalid."
        )

    scale_x = actual_frame_width / counting_line.frame_width
    scale_y = actual_frame_height / counting_line.frame_height

    line_start = Point(
        x=float(counting_line.x1) * scale_x,
        y=float(counting_line.y1) * scale_y,
    )

    line_end = Point(
        x=float(counting_line.x2) * scale_x,
        y=float(counting_line.y2) * scale_y,
    )

    print(
        "COUNTING LINE NORMALIZATION:",
        {
            "source_frame": (
                counting_line.frame_width,
                counting_line.frame_height,
            ),
            "actual_video_frame": (
                actual_frame_width,
                actual_frame_height,
            ),
            "original_line": (
                counting_line.x1,
                counting_line.y1,
                counting_line.x2,
                counting_line.y2,
            ),
            "normalized_line": (
                line_start.x,
                line_start.y,
                line_end.x,
                line_end.y,
            ),
        },
    )

    fps = video_capture.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 30.0

    frame_index = 0

    previous_centers: dict[int, Point] = {}
    counted_track_ids: set[int] = set()

    counts_by_class: dict[str, int] = defaultdict(int)
    counted_events: list[dict[str, Any]] = []

    try:
        while True:
            success, frame = video_capture.read()

            if not success:
                break

            results = model.track(
                source=frame,
                persist=True,
                tracker=settings.AI_TRACKER_CONFIG,
                classes=target_class_ids,
                conf=settings.AI_CONFIDENCE,
                iou=settings.AI_IOU,
                verbose=False,
            )

            if not results:
                frame_index += 1
                continue

            boxes = results[0].boxes

            if boxes is not None and len(boxes) > 0:
                detected_class_ids = boxes.cls.int().cpu().tolist()

                detected_names = [
                    model.names.get(class_id, str(class_id))
                    for class_id in detected_class_ids
                ]

                print(
                    f"FRAME {frame_index}: detected={detected_names}"
                )

            if boxes is None or boxes.id is None:
                frame_index += 1
                continue

            track_ids = boxes.id.int().cpu().tolist()
            class_ids = boxes.cls.int().cpu().tolist()
            xyxy_boxes = boxes.xyxy.cpu().tolist()

            for track_id, class_id, xyxy in zip(
                track_ids,
                class_ids,
                xyxy_boxes,
            ):
                x1, y1, x2, y2 = xyxy

                current_center = Point(
                    x=(x1 + x2) / 2,
                    y=(y1 + y2) / 2,
                )

                previous_center = previous_centers.get(track_id)

                class_name = model.names.get(
                    class_id,
                    str(class_id),
                )

                print(
                    "TRACK:",
                    {
                        "frame": frame_index,
                        "track_id": track_id,
                        "class": class_name,
                        "center": (
                            current_center.x,
                            current_center.y,
                        ),
                        "previous_center": (
                            None
                            if previous_center is None
                            else (
                                previous_center.x,
                                previous_center.y,
                            )
                        ),
                        "line_start": (
                            line_start.x,
                            line_start.y,
                        ),
                        "line_end": (
                            line_end.x,
                            line_end.y,
                        ),
                        "direction": counting_line.direction,
                    },
                )

                did_cross = False

                if previous_center is not None:
                    did_cross = crossed_counting_line(
                        previous_point=previous_center,
                        current_point=current_center,
                        line_start=line_start,
                        line_end=line_end,
                        direction=counting_line.direction,
                    )

                    print(
                        "CROSSING CHECK:",
                        {
                            "frame": frame_index,
                            "track_id": track_id,
                            "crossed": did_cross,
                        },
                    )

                if (
                    previous_center is not None
                    and track_id not in counted_track_ids
                    and did_cross
                ):
                    local_timestamp_seconds = frame_index / fps

                    counted_track_ids.add(track_id)
                    counts_by_class[class_name] += 1

                    counted_event = {
                        "track_id": track_id,
                        "vehicle_class": class_name,
                        "local_timestamp_seconds": local_timestamp_seconds,
                        "frame_index": frame_index,
                        "direction": counting_line.direction,
                    }

                    counted_events.append(counted_event)

                    print(
                        "VEHICLE COUNTED:",
                        counted_event,
                    )

                previous_centers[track_id] = current_center

            frame_index += 1

    finally:
        video_capture.release()

    result = {
        "total_count": sum(counts_by_class.values()),
        "counts_by_class": dict(counts_by_class),
        "events": counted_events,
    }

    print(
        "SEGMENT AI RESULT:",
        {
            "video_path": video_path,
            **result,
        },
    )

    return result
