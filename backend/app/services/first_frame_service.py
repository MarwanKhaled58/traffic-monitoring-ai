"""
First-frame extraction service.

This module extracts the first image frame from the first uploaded video
segment of a monitoring session.
"""

import uuid
from pathlib import Path

import cv2
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.session import MonitoringSession
from app.models.video_segment import VideoSegment


class FirstFrameExtractionError(Exception):
    """
    Raised when first-frame extraction fails.
    """


def get_or_create_first_frame(
    db: Session,
    session_id: uuid.UUID,
) -> str:
    """
    Extract and return the first-frame image path for a session.

    The first frame is extracted from segment_index = 1.
    If the frame already exists, it is returned directly.
    """

    settings = get_settings()

    monitoring_session = db.get(MonitoringSession, session_id)

    if monitoring_session is None:
        raise FirstFrameExtractionError("Session not found.")

    first_segment = db.execute(
        select(VideoSegment).where(
            VideoSegment.session_id == session_id,
            VideoSegment.segment_index == 1,
        )
    ).scalar_one_or_none()

    if first_segment is None:
        raise FirstFrameExtractionError(
            "First video segment has not been uploaded yet."
        )

    video_path = Path(first_segment.file_path)

    if not video_path.exists():
        raise FirstFrameExtractionError(
            "Uploaded video file was not found on disk."
        )

    session_frames_dir = Path(settings.FRAMES_DIR) / str(session_id)
    session_frames_dir.mkdir(parents=True, exist_ok=True)

    first_frame_path = session_frames_dir / "first_frame.jpg"

    if first_frame_path.exists():
        return str(first_frame_path)

    video_capture = cv2.VideoCapture(str(video_path))

    try:
        success, frame = video_capture.read()

        if not success or frame is None:
            raise FirstFrameExtractionError(
                "Could not read the first frame from the video."
            )

        saved = cv2.imwrite(str(first_frame_path), frame)

        if not saved:
            raise FirstFrameExtractionError(
                "Could not save the extracted first frame."
            )

        return str(first_frame_path)

    finally:
        video_capture.release()