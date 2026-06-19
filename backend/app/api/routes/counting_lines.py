"""
Counting line API routes.

These endpoints allow the frontend to store the counting line drawn by the user.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.counting_line import CountingLineCreate, CountingLineRead
from app.services.counting_line_service import (
    CountingLineValidationError,
    create_or_update_counting_line,
)


router = APIRouter()


@router.post(
    "/{session_id}/counting-line",
    response_model=CountingLineRead,
    status_code=status.HTTP_201_CREATED,
)
def set_counting_line(
    session_id: uuid.UUID,
    line_data: CountingLineCreate,
    db: Session = Depends(get_db),
) -> CountingLineRead:
    """
    Create or update the counting line for a session.
    """

    try:
        return create_or_update_counting_line(
            db=db,
            session_id=session_id,
            line_data=line_data,
        )

    except CountingLineValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save counting line.",
        )