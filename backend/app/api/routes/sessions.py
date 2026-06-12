"""
Session API routes.

These endpoints manage monitoring sessions.

A session represents the full recording workflow, for example:
- 1 hour total recording
- 4 video segments
- 15 minutes per segment
- process each segment as soon as it is uploaded
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.session import SessionCreate, SessionRead
from app.services.session_service import create_monitoring_session


router = APIRouter()


@router.post(
    "/",
    response_model=SessionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    session_data: SessionCreate,
    db: Session = Depends(get_db),
) -> SessionRead:
    """
    Create a new segmented monitoring session.

    The default request creates:
    - segmented recording mode
    - 1 hour total duration
    - 15 minute segment duration
    - 4 expected segments
    - process-on-upload strategy
    """

    try:
        return create_monitoring_session(
            db=db,
            session_data=session_data,
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create monitoring session.",
        )