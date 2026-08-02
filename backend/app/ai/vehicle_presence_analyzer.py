"""
Vehicle presence analyzer.

This module uses YOLO + ByteTrack to:
- detect supported vehicle classes;
- summarize tracked vehicles;
- classify tracks as moving or parked;
- discard extremely short unreliable detections;
- deduplicate fragmented parked tracks within one segment;
- return track-level results for database storage.

It does not require a counting line.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from math import hypot
from pathlib import Path
from typing import Any

import cv2
from ultralytics import YOLO

from app.core.config import get_settings


TARGET_CLASS_NAMES = {
    "car",
    "truck",
    "bus",
    "motorcycle",
}

# Temporary MVP value.
# A track must appear in at least this many frames to be stored.
MIN_VALID_TRACK_FRAMES = 3

MIN_MOVING_DISPLACEMENT_PIXELS = 25.0
MIN_MOVING_AVERAGE_SPEED_PIXELS_PER_SECOND = 8.0

PARKED_IOU_THRESHOLD = 0.45
PARKED_CENTER_DISTANCE_THRESHOLD = 30.0
MAX_TRACK_GAP_FRAMES = 30
MAX_TRACK_OVERLAP_FRAMES = 5

MOVING_FRAGMENT_ENDPOINT_DISTANCE_THRESHOLD = 35.0
MOVING_OVERLAP_ENDPOINT_DISTANCE_THRESHOLD = 22.0
MOVING_FRAGMENT_IOU_THRESHOLD = 0.45
MOVING_OVERLAP_IOU_THRESHOLD = 0.55
MAX_OVERLAPPING_FRAGMENT_LENGTH_RATIO = 0.30
MIN_OVERLAPPING_FRAGMENT_RATIO = 0.50


@dataclass
class Point:
    x: float
    y: float


@dataclass
class TrackAccumulator:
    track_id: int

    vehicle_class_votes: dict[str, int] = field(
        default_factory=lambda: defaultdict(int)
    )

    first_frame: int | None = None
    last_frame: int | None = None

    first_center: Point | None = None
    last_center: Point | None = None
    previous_center: Point | None = None

    first_bbox: tuple[float, float, float, float] | None = None
    last_bbox: tuple[float, float, float, float] | None = None

    tracked_frames_count: int = 0
    total_distance_pixels: float = 0.0

    def update(
        self,
        *,
        frame_index: int,
        vehicle_class: str,
        center: Point,
        bbox: tuple[float, float, float, float],
    ) -> None:
        self.vehicle_class_votes[vehicle_class] += 1

        if self.first_frame is None:
            self.first_frame = frame_index
            self.first_center = center
            self.first_bbox = bbox

        if self.previous_center is not None:
            self.total_distance_pixels += hypot(
                center.x - self.previous_center.x,
                center.y - self.previous_center.y,
            )

        self.previous_center = center
        self.last_center = center
        self.last_bbox = bbox
        self.last_frame = frame_index
        self.tracked_frames_count += 1

    def dominant_vehicle_class(self) -> str:
        if not self.vehicle_class_votes:
            return "unknown"

        return max(
            self.vehicle_class_votes.items(),
            key=lambda item: item[1],
        )[0]

    def displacement_pixels(self) -> float:
        if self.first_center is None or self.last_center is None:
            return 0.0

        return hypot(
            self.last_center.x - self.first_center.x,
            self.last_center.y - self.first_center.y,
        )

    def duration_seconds(self, fps: float) -> float:
        if (
            self.first_frame is None
            or self.last_frame is None
            or fps <= 0
        ):
            return 0.0

        return max(
            0.0,
            (self.last_frame - self.first_frame) / fps,
        )

    def average_speed_pixels_per_second(
        self,
        fps: float,
    ) -> float:
        duration = self.duration_seconds(fps)

        if duration <= 0:
            return 0.0

        return self.displacement_pixels() / duration

    def motion_status(self, fps: float) -> str:
        displacement = self.displacement_pixels()
        average_speed = self.average_speed_pixels_per_second(fps)

        if (
            displacement >= MIN_MOVING_DISPLACEMENT_PIXELS
            and average_speed
            >= MIN_MOVING_AVERAGE_SPEED_PIXELS_PER_SECOND
        ):
            return "moving"

        return "parked"

    def to_result(self, fps: float) -> dict[str, Any]:
        if (
            self.first_frame is None
            or self.last_frame is None
            or self.first_center is None
            or self.last_center is None
            or self.last_bbox is None
        ):
            raise RuntimeError(
                f"Track {self.track_id} is incomplete."
            )

        bbox_x1, bbox_y1, bbox_x2, bbox_y2 = self.last_bbox

        return {
            "source_track_id": self.track_id,
            "vehicle_class": self.dominant_vehicle_class(),
            "motion_status": self.motion_status(fps),
            "first_frame": self.first_frame,
            "last_frame": self.last_frame,
            "tracked_frames_count": self.tracked_frames_count,
            "first_timestamp_seconds": self.first_frame / fps,
            "last_timestamp_seconds": self.last_frame / fps,
            "first_center_x": self.first_center.x,
            "first_center_y": self.first_center.y,
            "last_center_x": self.last_center.x,
            "last_center_y": self.last_center.y,
            "total_distance_pixels": self.total_distance_pixels,
            "displacement_pixels": self.displacement_pixels(),
            "average_speed_pixels_per_second":
                self.average_speed_pixels_per_second(fps),
            "bbox_x1": bbox_x1,
            "bbox_y1": bbox_y1,
            "bbox_x2": bbox_x2,
            "bbox_y2": bbox_y2,
            "merged_source_track_ids": [self.track_id],
        }


def _get_target_class_ids(model: YOLO) -> list[int]:
    return [
        class_id
        for class_id, class_name in model.names.items()
        if class_name in TARGET_CLASS_NAMES
    ]


def _bbox_from_track(
    track: dict[str, Any],
) -> tuple[float, float, float, float]:
    return (
        float(track["bbox_x1"]),
        float(track["bbox_y1"]),
        float(track["bbox_x2"]),
        float(track["bbox_y2"]),
    )


def _bbox_iou(
    first_bbox: tuple[float, float, float, float],
    second_bbox: tuple[float, float, float, float],
) -> float:
    ax1, ay1, ax2, ay2 = first_bbox
    bx1, by1, bx2, by2 = second_bbox

    intersection_x1 = max(ax1, bx1)
    intersection_y1 = max(ay1, by1)
    intersection_x2 = min(ax2, bx2)
    intersection_y2 = min(ay2, by2)

    if (
        intersection_x2 <= intersection_x1
        or intersection_y2 <= intersection_y1
    ):
        return 0.0

    intersection_area = (
        intersection_x2 - intersection_x1
    ) * (
        intersection_y2 - intersection_y1
    )

    first_area = (
        max(0.0, ax2 - ax1)
        * max(0.0, ay2 - ay1)
    )

    second_area = (
        max(0.0, bx2 - bx1)
        * max(0.0, by2 - by1)
    )

    union_area = (
        first_area
        + second_area
        - intersection_area
    )

    if union_area <= 0:
        return 0.0

    return intersection_area / union_area


def _parked_center_distance(
    earlier_track: dict[str, Any],
    later_track: dict[str, Any],
) -> float:
    return hypot(
        float(earlier_track["last_center_x"])
        - float(later_track["first_center_x"]),
        float(earlier_track["last_center_y"])
        - float(later_track["first_center_y"]),
    )


def _tracks_temporally_compatible(
    earlier_track: dict[str, Any],
    later_track: dict[str, Any],
) -> bool:
    earlier_last_frame = int(
        earlier_track["last_frame"]
    )
    later_first_frame = int(
        later_track["first_frame"]
    )

    gap_frames = later_first_frame - earlier_last_frame

    # A small overlap can occur when ByteTrack briefly creates two IDs
    # for one physical parked vehicle.
    if gap_frames < -MAX_TRACK_OVERLAP_FRAMES:
        return False

    return gap_frames <= MAX_TRACK_GAP_FRAMES


def _same_parked_vehicle(
    first_track: dict[str, Any],
    second_track: dict[str, Any],
) -> bool:
    if first_track["motion_status"] != "parked":
        return False

    if second_track["motion_status"] != "parked":
        return False

    if int(first_track["first_frame"]) <= int(
        second_track["first_frame"]
    ):
        earlier_track = first_track
        later_track = second_track
    else:
        earlier_track = second_track
        later_track = first_track

    if not _tracks_temporally_compatible(
        earlier_track,
        later_track,
    ):
        return False

    iou = _bbox_iou(
        _bbox_from_track(earlier_track),
        _bbox_from_track(later_track),
    )

    center_distance = _parked_center_distance(
        earlier_track,
        later_track,
    )

    # Geometry is allowed to override a temporary car/truck class flip.
    return (
        iou >= PARKED_IOU_THRESHOLD
        or center_distance
        <= PARKED_CENTER_DISTANCE_THRESHOLD
    )


def _select_merged_vehicle_class(
    first_track: dict[str, Any],
    second_track: dict[str, Any],
) -> str:
    first_frames = int(
        first_track["tracked_frames_count"]
    )
    second_frames = int(
        second_track["tracked_frames_count"]
    )

    if second_frames > first_frames:
        return str(second_track["vehicle_class"])

    return str(first_track["vehicle_class"])


def _merge_parked_tracks(
    base_track: dict[str, Any],
    duplicate_track: dict[str, Any],
) -> dict[str, Any]:
    if int(base_track["first_frame"]) <= int(
        duplicate_track["first_frame"]
    ):
        earlier_track = base_track
        later_track = duplicate_track
    else:
        earlier_track = duplicate_track
        later_track = base_track

    merged_source_track_ids = list(
        dict.fromkeys(
            [
                *base_track.get(
                    "merged_source_track_ids",
                    [],
                ),
                *duplicate_track.get(
                    "merged_source_track_ids",
                    [],
                ),
            ]
        )
    )

    first_center_x = float(
        earlier_track["first_center_x"]
    )
    first_center_y = float(
        earlier_track["first_center_y"]
    )
    last_center_x = float(
        later_track["last_center_x"]
    )
    last_center_y = float(
        later_track["last_center_y"]
    )

    first_timestamp = min(
        float(base_track["first_timestamp_seconds"]),
        float(
            duplicate_track["first_timestamp_seconds"]
        ),
    )

    last_timestamp = max(
        float(base_track["last_timestamp_seconds"]),
        float(
            duplicate_track["last_timestamp_seconds"]
        ),
    )

    duration_seconds = max(
        0.0,
        last_timestamp - first_timestamp,
    )

    displacement = hypot(
        last_center_x - first_center_x,
        last_center_y - first_center_y,
    )

    average_speed = (
        displacement / duration_seconds
        if duration_seconds > 0
        else 0.0
    )

    merged_track = dict(base_track)

    merged_track.update(
        {
            "source_track_id": int(
                earlier_track["source_track_id"]
            ),
            "vehicle_class":
                _select_merged_vehicle_class(
                    base_track,
                    duplicate_track,
                ),
            "motion_status": "parked",
            "first_frame": min(
                int(base_track["first_frame"]),
                int(duplicate_track["first_frame"]),
            ),
            "last_frame": max(
                int(base_track["last_frame"]),
                int(duplicate_track["last_frame"]),
            ),
            "tracked_frames_count": (
                int(base_track["tracked_frames_count"])
                + int(
                    duplicate_track[
                        "tracked_frames_count"
                    ]
                )
            ),
            "first_timestamp_seconds": first_timestamp,
            "last_timestamp_seconds": last_timestamp,
            "first_center_x": first_center_x,
            "first_center_y": first_center_y,
            "last_center_x": last_center_x,
            "last_center_y": last_center_y,
            "total_distance_pixels": (
                float(
                    base_track["total_distance_pixels"]
                )
                + float(
                    duplicate_track[
                        "total_distance_pixels"
                    ]
                )
            ),
            "displacement_pixels": displacement,
            "average_speed_pixels_per_second":
                average_speed,
            "bbox_x1": float(later_track["bbox_x1"]),
            "bbox_y1": float(later_track["bbox_y1"]),
            "bbox_x2": float(later_track["bbox_x2"]),
            "bbox_y2": float(later_track["bbox_y2"]),
            "merged_source_track_ids":
                merged_source_track_ids,
        }
    )

    return merged_track


def _deduplicate_same_segment_parked_tracks(
    tracks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    moving_tracks = [
        track
        for track in tracks
        if track["motion_status"] == "moving"
    ]

    parked_tracks = sorted(
        [
            track
            for track in tracks
            if track["motion_status"] == "parked"
        ],
        key=lambda track: int(track["first_frame"]),
    )

    unique_parked_tracks: list[dict[str, Any]] = []

    for candidate_track in parked_tracks:
        duplicate_index: int | None = None

        for index, existing_track in enumerate(
            unique_parked_tracks
        ):
            if _same_parked_vehicle(
                existing_track,
                candidate_track,
            ):
                duplicate_index = index
                break

        if duplicate_index is None:
            unique_parked_tracks.append(
                dict(candidate_track)
            )
            continue

        unique_parked_tracks[duplicate_index] = (
            _merge_parked_tracks(
                unique_parked_tracks[duplicate_index],
                candidate_track,
            )
        )

    return moving_tracks + unique_parked_tracks

def _track_endpoint_distance(
    first_track: dict[str, Any],
    second_track: dict[str, Any],
) -> float:
    first_points = (
        (
            float(first_track["first_center_x"]),
            float(first_track["first_center_y"]),
        ),
        (
            float(first_track["last_center_x"]),
            float(first_track["last_center_y"]),
        ),
    )

    second_points = (
        (
            float(second_track["first_center_x"]),
            float(second_track["first_center_y"]),
        ),
        (
            float(second_track["last_center_x"]),
            float(second_track["last_center_y"]),
        ),
    )

    return min(
        hypot(
            first_x - second_x,
            first_y - second_y,
        )
        for first_x, first_y in first_points
        for second_x, second_y in second_points
    )


def _same_moving_vehicle_fragment(
    first_track: dict[str, Any],
    second_track: dict[str, Any],
) -> bool:
    if first_track["motion_status"] != "moving":
        return False

    if second_track["motion_status"] != "moving":
        return False

    if (
        str(first_track["vehicle_class"])
        != str(second_track["vehicle_class"])
    ):
        return False

    if int(first_track["first_frame"]) <= int(
        second_track["first_frame"]
    ):
        earlier_track = first_track
        later_track = second_track
    else:
        earlier_track = second_track
        later_track = first_track

    gap_frames = (
        int(later_track["first_frame"])
        - int(earlier_track["last_frame"])
    )

    endpoint_distance = _track_endpoint_distance(
        earlier_track,
        later_track,
    )

    iou = _bbox_iou(
        _bbox_from_track(earlier_track),
        _bbox_from_track(later_track),
    )

    if gap_frames >= -MAX_TRACK_OVERLAP_FRAMES:
        return (
            gap_frames <= MAX_TRACK_GAP_FRAMES
            and (
                endpoint_distance
                <= MOVING_FRAGMENT_ENDPOINT_DISTANCE_THRESHOLD
                or iou >= MOVING_FRAGMENT_IOU_THRESHOLD
            )
        )

    overlap_start = max(
        int(first_track["first_frame"]),
        int(second_track["first_frame"]),
    )

    overlap_end = min(
        int(first_track["last_frame"]),
        int(second_track["last_frame"]),
    )

    overlap_frames = max(
        0,
        overlap_end - overlap_start + 1,
    )

    first_length = max(
        1,
        int(first_track["tracked_frames_count"]),
    )

    second_length = max(
        1,
        int(second_track["tracked_frames_count"]),
    )

    shorter_length = min(
        first_length,
        second_length,
    )

    longer_length = max(
        first_length,
        second_length,
    )

    short_fragment_limit = max(
        15,
        int(
            longer_length
            * MAX_OVERLAPPING_FRAGMENT_LENGTH_RATIO
        ),
    )

    overlap_ratio = (
        overlap_frames / shorter_length
    )

    return (
        shorter_length <= short_fragment_limit
        and overlap_ratio
        >= MIN_OVERLAPPING_FRAGMENT_RATIO
        and (
            endpoint_distance
            <= MOVING_OVERLAP_ENDPOINT_DISTANCE_THRESHOLD
            or iou >= MOVING_OVERLAP_IOU_THRESHOLD
        )
    )


def _merge_moving_track_fragments(
    first_track: dict[str, Any],
    second_track: dict[str, Any],
) -> dict[str, Any]:
    earliest_track = min(
        (first_track, second_track),
        key=lambda track: int(track["first_frame"]),
    )

    latest_track = max(
        (first_track, second_track),
        key=lambda track: int(track["last_frame"]),
    )

    first_frame = min(
        int(first_track["first_frame"]),
        int(second_track["first_frame"]),
    )

    last_frame = max(
        int(first_track["last_frame"]),
        int(second_track["last_frame"]),
    )

    first_timestamp = min(
        float(first_track["first_timestamp_seconds"]),
        float(second_track["first_timestamp_seconds"]),
    )

    last_timestamp = max(
        float(first_track["last_timestamp_seconds"]),
        float(second_track["last_timestamp_seconds"]),
    )

    first_center_x = float(
        earliest_track["first_center_x"]
    )

    first_center_y = float(
        earliest_track["first_center_y"]
    )

    last_center_x = float(
        latest_track["last_center_x"]
    )

    last_center_y = float(
        latest_track["last_center_y"]
    )

    displacement = hypot(
        last_center_x - first_center_x,
        last_center_y - first_center_y,
    )

    duration_seconds = max(
        0.0,
        last_timestamp - first_timestamp,
    )

    average_speed = (
        displacement / duration_seconds
        if duration_seconds > 0
        else 0.0
    )

    motion_status = (
        "moving"
        if (
            displacement
            >= MIN_MOVING_DISPLACEMENT_PIXELS
            and average_speed
            >= MIN_MOVING_AVERAGE_SPEED_PIXELS_PER_SECOND
        )
        else "parked"
    )

    first_interval_end = int(
        first_track["last_frame"]
    )

    second_interval_start = int(
        second_track["first_frame"]
    )

    intervals_overlap = (
        second_interval_start <= first_interval_end
        if int(first_track["first_frame"])
        <= int(second_track["first_frame"])
        else int(first_track["first_frame"])
        <= int(second_track["last_frame"])
    )

    if intervals_overlap:
        total_distance = max(
            float(first_track["total_distance_pixels"]),
            float(second_track["total_distance_pixels"]),
        )
    else:
        total_distance = (
            float(first_track["total_distance_pixels"])
            + float(second_track["total_distance_pixels"])
        )

    merged_source_track_ids = list(
        dict.fromkeys(
            [
                *first_track.get(
                    "merged_source_track_ids",
                    [
                        int(
                            first_track[
                                "source_track_id"
                            ]
                        )
                    ],
                ),
                *second_track.get(
                    "merged_source_track_ids",
                    [
                        int(
                            second_track[
                                "source_track_id"
                            ]
                        )
                    ],
                ),
            ]
        )
    )

    merged_track = dict(
        max(
            (first_track, second_track),
            key=lambda track: int(
                track["tracked_frames_count"]
            ),
        )
    )

    merged_track.update(
        {
            "source_track_id": int(
                earliest_track["source_track_id"]
            ),
            "vehicle_class":
                _select_merged_vehicle_class(
                    first_track,
                    second_track,
                ),
            "motion_status": motion_status,
            "first_frame": first_frame,
            "last_frame": last_frame,
            "tracked_frames_count": min(
                last_frame - first_frame + 1,
                int(
                    first_track[
                        "tracked_frames_count"
                    ]
                )
                + int(
                    second_track[
                        "tracked_frames_count"
                    ]
                ),
            ),
            "first_timestamp_seconds": first_timestamp,
            "last_timestamp_seconds": last_timestamp,
            "first_center_x": first_center_x,
            "first_center_y": first_center_y,
            "last_center_x": last_center_x,
            "last_center_y": last_center_y,
            "total_distance_pixels": total_distance,
            "displacement_pixels": displacement,
            "average_speed_pixels_per_second":
                average_speed,
            "bbox_x1": float(
                latest_track["bbox_x1"]
            ),
            "bbox_y1": float(
                latest_track["bbox_y1"]
            ),
            "bbox_x2": float(
                latest_track["bbox_x2"]
            ),
            "bbox_y2": float(
                latest_track["bbox_y2"]
            ),
            "merged_source_track_ids":
                merged_source_track_ids,
        }
    )

    return merged_track


def _deduplicate_same_segment_moving_tracks(
    tracks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    parked_tracks = [
        track
        for track in tracks
        if track["motion_status"] == "parked"
    ]

    moving_tracks = sorted(
        [
            track
            for track in tracks
            if track["motion_status"] == "moving"
        ],
        key=lambda track: int(track["first_frame"]),
    )

    unique_moving_tracks: list[dict[str, Any]] = []

    for candidate_track in moving_tracks:
        duplicate_index: int | None = None

        for index, existing_track in enumerate(
            unique_moving_tracks
        ):
            if _same_moving_vehicle_fragment(
                existing_track,
                candidate_track,
            ):
                duplicate_index = index
                break

        if duplicate_index is None:
            unique_moving_tracks.append(
                dict(candidate_track)
            )
            continue

        unique_moving_tracks[duplicate_index] = (
            _merge_moving_track_fragments(
                unique_moving_tracks[
                    duplicate_index
                ],
                candidate_track,
            )
        )

    return unique_moving_tracks + parked_tracks


def _deduplicate_same_segment_tracks(
    tracks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    parked_deduplicated_tracks = (
        _deduplicate_same_segment_parked_tracks(
            tracks
        )
    )

    return _deduplicate_same_segment_moving_tracks(
        parked_deduplicated_tracks
    )




def analyze_vehicle_presence(
    video_path: str,
) -> dict[str, Any]:
    """
    Analyze one video segment and return deduplicated track summaries.
    """

    settings = get_settings()
    video_file = Path(video_path)

    if not video_file.exists():
        raise FileNotFoundError(
            f"Video file not found: {video_path}"
        )

    model = YOLO(settings.AI_MODEL_PATH)
    target_class_ids = _get_target_class_ids(model)

    if not target_class_ids:
        raise RuntimeError(
            "No supported vehicle classes were found in the model."
        )

    video_capture = cv2.VideoCapture(
        str(video_file)
    )

    if not video_capture.isOpened():
        raise RuntimeError(
            "Could not open video file for presence analysis."
        )

    fps = video_capture.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 30.0

    frame_width = int(
        video_capture.get(
            cv2.CAP_PROP_FRAME_WIDTH
        )
    )

    frame_height = int(
        video_capture.get(
            cv2.CAP_PROP_FRAME_HEIGHT
        )
    )

    tracks: dict[int, TrackAccumulator] = {}

    frame_index = 0
    frames_with_vehicle_detections = 0
    frames_with_track_ids = 0
    total_vehicle_detections = 0
    total_tracked_detections = 0

    detected_classes_counter: dict[str, int] = (
        defaultdict(int)
    )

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

            if boxes is None or len(boxes) == 0:
                frame_index += 1
                continue

            class_ids = (
                boxes.cls.int().cpu().tolist()
            )

            frames_with_vehicle_detections += 1
            total_vehicle_detections += len(
                class_ids
            )

            for class_id in class_ids:
                class_name = model.names.get(
                    class_id,
                    str(class_id),
                )
                detected_classes_counter[
                    class_name
                ] += 1

            if boxes.id is None:
                frame_index += 1
                continue

            frames_with_track_ids += 1

            track_ids = (
                boxes.id.int().cpu().tolist()
            )

            xyxy_boxes = (
                boxes.xyxy.cpu().tolist()
            )

            total_tracked_detections += len(
                track_ids
            )

            for track_id, class_id, xyxy in zip(
                track_ids,
                class_ids,
                xyxy_boxes,
            ):
                x1, y1, x2, y2 = map(
                    float,
                    xyxy,
                )

                center = Point(
                    x=(x1 + x2) / 2.0,
                    y=(y1 + y2) / 2.0,
                )

                vehicle_class = model.names.get(
                    class_id,
                    str(class_id),
                )

                track = tracks.get(track_id)

                if track is None:
                    track = TrackAccumulator(
                        track_id=track_id
                    )
                    tracks[track_id] = track

                track.update(
                    frame_index=frame_index,
                    vehicle_class=vehicle_class,
                    center=center,
                    bbox=(x1, y1, x2, y2),
                )

            frame_index += 1

    finally:
        video_capture.release()

    all_track_lengths = {
        str(track_id):
            track.tracked_frames_count
        for track_id, track in tracks.items()
    }

    raw_track_results = [
        track.to_result(fps)
        for track in tracks.values()
        if (
            track.tracked_frames_count
            >= MIN_VALID_TRACK_FRAMES
        )
    ]

    rejected_short_track_count = (
        len(tracks) - len(raw_track_results)
    )

    track_results = (
        _deduplicate_same_segment_tracks(
            raw_track_results
        )
    )

    moving_counts_by_class: dict[str, int] = (
        defaultdict(int)
    )
    parked_counts_by_class: dict[str, int] = (
        defaultdict(int)
    )

    for track in track_results:
        vehicle_class = str(
            track["vehicle_class"]
        )

        if track["motion_status"] == "moving":
            moving_counts_by_class[
                vehicle_class
            ] += 1
        else:
            parked_counts_by_class[
                vehicle_class
            ] += 1

    result = {
        "video_path": video_path,
        "frame_width": frame_width,
        "frame_height": frame_height,
        "fps": fps,
        "frame_count": frame_index,
        "video_duration_seconds": (
            frame_index / fps
            if fps > 0
            else 0.0
        ),
        "minimum_valid_track_frames":
            MIN_VALID_TRACK_FRAMES,
        "frames_with_vehicle_detections":
            frames_with_vehicle_detections,
        "frames_with_track_ids":
            frames_with_track_ids,
        "total_vehicle_detections":
            total_vehicle_detections,
        "total_tracked_detections":
            total_tracked_detections,
        "detected_classes": dict(
            detected_classes_counter
        ),
        "raw_tracker_track_count": len(
            tracks
        ),
        "all_track_lengths":
            all_track_lengths,
        "rejected_short_track_count":
            rejected_short_track_count,
        "raw_valid_track_count": len(
            raw_track_results
        ),
        "valid_track_count": len(
            track_results
        ),
        "same_segment_duplicates_removed": (
            len(raw_track_results)
            - len(track_results)
        ),
        "moving_vehicle_count": sum(
            moving_counts_by_class.values()
        ),
        "parked_vehicle_count": sum(
            parked_counts_by_class.values()
        ),
        "moving_counts_by_class": dict(
            moving_counts_by_class
        ),
        "parked_counts_by_class": dict(
            parked_counts_by_class
        ),
        "tracks": track_results,
    }

    print(
        "PRESENCE ANALYZER SUMMARY:",
        {
            "video_path": video_path,
            "frame_count": frame_index,
            "frames_with_vehicle_detections":
                frames_with_vehicle_detections,
            "frames_with_track_ids":
                frames_with_track_ids,
            "raw_tracker_track_count":
                len(tracks),
            "raw_valid_track_count":
                len(raw_track_results),
            "final_track_count":
                len(track_results),
            "moving_vehicle_count":
                result["moving_vehicle_count"],
            "parked_vehicle_count":
                result["parked_vehicle_count"],
        },
    )

    return result
    