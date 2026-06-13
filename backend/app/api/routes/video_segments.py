"""
Video segment upload routes.

These endpoints receive video segments for a monitoring session.
"""

import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.video_segment import VideoSegmentRead
from app.services.video_segment_service import (
    VideoSegmentValidationError,
    upload_video_segment,
)


router = APIRouter()


@router.post(
    "/{session_id}/video-segments",
    response_model=VideoSegmentRead,
    status_code=status.HTTP_201_CREATED,
)
def upload_segment(
    session_id: uuid.UUID,
    segment_index: int = Form(...),
    segment_start_time_seconds: int = Form(...),
    segment_end_time_seconds: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> VideoSegmentRead:
    """
    Upload one video segment for a monitoring session.

    The frontend should call this endpoint automatically after each
    15-minute recording segment ends.
    """

    try:
        return upload_video_segment(
            db=db,
            session_id=session_id,
            segment_index=segment_index,
            segment_start_time_seconds=segment_start_time_seconds,
            segment_end_time_seconds=segment_end_time_seconds,
            file=file,
        )

    except VideoSegmentValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload video segment.",
        )