"""
Video segment upload routes.

These endpoints receive video segments for a monitoring session.
"""

import uuid

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.jobs.segment_processing_job import process_segment_job
from app.schemas.video_segment import VideoSegmentUploadResponse
from app.services.processing_job_service import create_segment_processing_job
from app.services.video_segment_service import (
    VideoSegmentValidationError,
    upload_video_segment,
)

router = APIRouter()


@router.post(
    "/{session_id}/video-segments",
    response_model=VideoSegmentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_segment(
    session_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    segment_index: int = Form(...),
    segment_start_time_seconds: int = Form(...),
    segment_end_time_seconds: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> VideoSegmentUploadResponse:
    """
    Upload one video segment for a monitoring session.
    """

    try:
        video_segment = upload_video_segment(
            db=db,
            session_id=session_id,
            segment_index=segment_index,
            segment_start_time_seconds=segment_start_time_seconds,
            segment_end_time_seconds=segment_end_time_seconds,
            file=file,
        )

        processing_job = create_segment_processing_job(
            db=db,
            session_id=session_id,
            video_segment_id=video_segment.id,
        )

        background_tasks.add_task(
            process_segment_job,
            processing_job.id,
        )

        return VideoSegmentUploadResponse(
            video_segment=video_segment,
            processing_job=processing_job,
        )

    except VideoSegmentValidationError as error:
        print(f"VIDEO SEGMENT VALIDATION ERROR: {error}")

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except SQLAlchemyError as error:
        print(f"SQL ERROR: {error}")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload video segment.",
        )
