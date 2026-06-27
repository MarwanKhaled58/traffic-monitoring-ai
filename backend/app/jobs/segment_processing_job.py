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
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from app.ai.vehicle_counter import process_video_segment_with_ai
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.counting_line import CountingLine
from app.models.processing_job import ProcessingJob
from app.models.video_segment import VideoSegment
from app.services.result_service import store_segment_ai_results


def process_segment_job(job_id: uuid.UUID) -> None:
    """
    Process one uploaded video segment in the background.
    """

    db = SessionLocal()
    settings = get_settings()

    try:
        processing_job = db.get(ProcessingJob, job_id)

        if processing_job is None:
            return

        video_segment = None

        if processing_job.video_segment_id is not None:
            video_segment = db.get(VideoSegment, processing_job.video_segment_id)

        if video_segment is None:
            processing_job.status = "failed"
            processing_job.error_message = "Video segment not found."
            processing_job.completed_at = datetime.now(timezone.utc)
            db.commit()
            return

        counting_line = db.execute(
            select(CountingLine).where(
                CountingLine.session_id == processing_job.session_id
            )
        ).scalar_one_or_none()

        if counting_line is None:
            processing_job.status = "waiting_for_counting_line"
            video_segment.processing_status = "waiting_for_counting_line"
            db.commit()
            return

        processing_job.status = "processing"
        processing_job.started_at = datetime.now(timezone.utc)
        video_segment.processing_status = "processing"
        db.commit()

        ai_result = process_video_segment_with_ai(
            video_path=video_segment.file_path,
            counting_line=counting_line,
        )

        output_dir = (
            Path(settings.AI_OUTPUT_DIR)
            / str(processing_job.session_id)
        )
        output_dir.mkdir(parents=True, exist_ok=True)

        output_path = output_dir / f"segment_{video_segment.segment_index}_result.json"

        with open(output_path, "w", encoding="utf-8") as output_file:
            json.dump(ai_result, output_file, indent=2)

        processing_job.status = "completed"
        processing_job.completed_at = datetime.now(timezone.utc)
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
        ai_result = process_video_segment_with_ai(
            video_path=video_segment.file_path,
            counting_line=counting_line,
        )

        store_segment_ai_results(
            db=db,
            processing_job=processing_job,
            video_segment=video_segment,
            ai_result=ai_result,
        )

    finally:
        db.close()