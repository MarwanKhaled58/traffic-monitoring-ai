"""
Video segment service layer.

This module contains business logic for validating and storing uploaded
video segments.
"""

import uuid

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.session import MonitoringSession
from app.models.video_segment import VideoSegment
from app.storage.local_storage import build_segment_storage_path, save_upload_file


ALLOWED_VIDEO_CONTENT_TYPES = {
    "video/mp4",
    "video/mpeg",
    "video/quicktime",
    "video/x-msvideo",
    "video/x-matroska",
    "video/webm",
}


class VideoSegmentValidationError(Exception):
    """
    Raised when video segment upload validation fails.
    """


def upload_video_segment(
    db: Session,
    session_id: uuid.UUID,
    segment_index: int,
    segment_start_time_seconds: int,
    segment_end_time_seconds: int,
    file: UploadFile,
) -> VideoSegment:
    """
    Validate, store, and register a video segment.
    """

    settings = get_settings()

    monitoring_session = db.get(MonitoringSession, session_id)

    if monitoring_session is None:
        raise VideoSegmentValidationError("Session not found.")

    if monitoring_session.status in {"completed", "cancelled", "failed"}:
        raise VideoSegmentValidationError(
            "Cannot upload segments to a closed session."
        )

    if segment_index < 1 or segment_index > monitoring_session.expected_segments_count:
        raise VideoSegmentValidationError(
            "segment_index is outside the expected segment range."
        )

    if segment_end_time_seconds <= segment_start_time_seconds:
        raise VideoSegmentValidationError(
            "segment_end_time_seconds must be greater than segment_start_time_seconds."
        )

    existing_segment = db.execute(
        select(VideoSegment).where(
            VideoSegment.session_id == session_id,
            VideoSegment.segment_index == segment_index,
        )
    ).scalar_one_or_none()

    if existing_segment is not None:
        raise VideoSegmentValidationError(
            "This segment_index has already been uploaded for this session."
        )

    if file.content_type not in ALLOWED_VIDEO_CONTENT_TYPES:
        raise VideoSegmentValidationError(
            f"Unsupported video content type: {file.content_type}"
        )

    stored_filename, file_path = build_segment_storage_path(
        upload_dir=settings.UPLOAD_DIR,
        session_id=session_id,
        segment_index=segment_index,
        original_filename=file.filename or "uploaded_video.mp4",
    )

    file_size_bytes = save_upload_file(
        upload_file=file,
        file_path=file_path,
    )

    max_size_bytes = settings.MAX_VIDEO_SIZE_MB * 1024 * 1024

    if file_size_bytes > max_size_bytes:
        raise VideoSegmentValidationError(
            f"Video file exceeds max size of {settings.MAX_VIDEO_SIZE_MB} MB."
        )

    video_segment = VideoSegment(
        session_id=session_id,
        segment_index=segment_index,
        segment_start_time_seconds=segment_start_time_seconds,
        segment_end_time_seconds=segment_end_time_seconds,
        original_filename=file.filename or "uploaded_video.mp4",
        stored_filename=stored_filename,
        file_path=file_path,
        content_type=file.content_type,
        file_size_bytes=file_size_bytes,
        status="uploaded",
        processing_status="queued",
    )

    monitoring_session.received_segments_count += 1

    if monitoring_session.status == "created":
        monitoring_session.status = "uploading"

    try:
        db.add(video_segment)
        db.add(monitoring_session)
        db.commit()
        db.refresh(video_segment)

        return video_segment

    except SQLAlchemyError:
        db.rollback()
        raise