"""
Segment processing background job.

This is a placeholder job for Part 9.

Later, in the AI integration part, this function will run:
- YOLO detection
- ByteTrack tracking
- line-crossing counting
- event storage
- summary aggregation
"""

import uuid
from datetime import datetime, timezone

from app.db.session import SessionLocal
from app.models.processing_job import ProcessingJob
from app.models.video_segment import VideoSegment


def process_segment_job(job_id: uuid.UUID) -> None:
    """
    Process one uploaded video segment in the background.

    Current Part 9 behavior:
    - mark job as processing
    - mark video segment as processing
    - immediately mark as completed

    Real AI processing will be added later.
    """

    db = SessionLocal()

    try:
        processing_job = db.get(ProcessingJob, job_id)

        if processing_job is None:
            return

        video_segment = None

        if processing_job.video_segment_id is not None:
            video_segment = db.get(VideoSegment, processing_job.video_segment_id)

        processing_job.status = "processing"
        processing_job.started_at = datetime.now(timezone.utc)

        if video_segment is not None:
            video_segment.processing_status = "processing"

        db.commit()

        # Placeholder for real AI processing.
        # YOLO + ByteTrack + counting logic will be added in a later part.

        processing_job.status = "completed"
        processing_job.completed_at = datetime.now(timezone.utc)

        if video_segment is not None:
            video_segment.processing_status = "completed"

        db.commit()

    except Exception as error:
        db.rollback()

        processing_job = db.get(ProcessingJob, job_id)

        if processing_job is not None:
            processing_job.status = "failed"
            processing_job.error_message = str(error)
            processing_job.completed_at = datetime.now(timezone.utc)
            db.commit()

    finally:
        db.close()