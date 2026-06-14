"""
Frame extraction routes.

These endpoints provide image frames needed by the frontend.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.first_frame_service import (
    FirstFrameExtractionError,
    get_or_create_first_frame,
)


router = APIRouter()


@router.get("/{session_id}/first-frame")
def get_first_frame(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> FileResponse:
    """
    Return the first frame image for a monitoring session.

    The image is extracted from video segment 1.
    """

    try:
        first_frame_path = get_or_create_first_frame(
            db=db,
            session_id=session_id,
        )

        return FileResponse(
            path=first_frame_path,
            media_type="image/jpeg",
            filename="first_frame.jpg",
        )

    except FirstFrameExtractionError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )