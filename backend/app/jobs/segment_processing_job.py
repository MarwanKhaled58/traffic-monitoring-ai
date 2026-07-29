"""
Segment processing background job.

This job runs:
- YOLO detection;
- ByteTrack tracking;
- moving/parked classification;
- same-segment track deduplication;
- vehicle-track storage;
- AI output JSON generation.

This version does not require a counting line.
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.ai.vehicle_presence_analyzer import analyze_vehicle_presence
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.processing_job import ProcessingJob
from app.models.video_segment import VideoSegment
from app.services.vehicle_track_service import store_vehicle_tracks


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
            video_segment = db.get(
                VideoSegment,
                processing_job.video_segment_id,
            )

        if video_segment is None:
            processing_job.status = "failed"
            processing_job.error_message = "Video segment not found."
            processing_job.completed_at = datetime.now(timezone.utc)
            db.commit()
            return

        processing_job.status = "processing"
        processing_job.error_message = None
        processing_job.started_at = datetime.now(timezone.utc)

        video_segment.processing_status = "processing"

        db.commit()

        ai_result = analyze_vehicle_presence(
            video_path=video_segment.file_path,
        )

        output_dir = (
            Path(settings.AI_OUTPUT_DIR)
            / str(processing_job.session_id)
        )
        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        output_path = (
            output_dir
            / (
                f"segment_{video_segment.segment_index}"
                "_presence_result.json"
            )
        )

        with open(
            output_path,
            "w",
            encoding="utf-8",
        ) as output_file:
            json.dump(
                ai_result,
                output_file,
                indent=2,
            )

        stored_tracks = store_vehicle_tracks(
            db=db,
            processing_job=processing_job,
            video_segment=video_segment,
            ai_result=ai_result,
        )

        processing_job.status = "completed"
        processing_job.error_message = None
        processing_job.completed_at = datetime.now(timezone.utc)

        video_segment.processing_status = "completed"

        db.commit()

        print(
            "PRESENCE ANALYSIS COMPLETED:",
            {
                "job_id": str(processing_job.id),
                "session_id": str(processing_job.session_id),
                "segment_index": video_segment.segment_index,
                "stored_tracks": len(stored_tracks),
                "moving_vehicle_count": ai_result.get(
                    "moving_vehicle_count",
                    0,
                ),
                "parked_vehicle_count": ai_result.get(
                    "parked_vehicle_count",
                    0,
                ),
                "same_segment_duplicates_removed": ai_result.get(
                    "same_segment_duplicates_removed",
                    0,
                ),
                "output_path": str(output_path),
            },
        )

    except Exception as error:
        db.rollback()

        processing_job = db.get(
            ProcessingJob,
            job_id,
        )

        if processing_job is not None:
            processing_job.status = "failed"
            processing_job.error_message = str(error)
            processing_job.completed_at = datetime.now(timezone.utc)

            if processing_job.video_segment_id is not None:
                failed_segment = db.get(
                    VideoSegment,
                    processing_job.video_segment_id,
                )

                if failed_segment is not None:
                    failed_segment.processing_status = "failed"

            db.commit()

        print(
            "PRESENCE ANALYSIS FAILED:",
            {
                "job_id": str(job_id),
                "error": str(error),
            },
        )

    finally:
        db.close()
