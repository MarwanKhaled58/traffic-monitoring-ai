"""
Counting line API routes.

These endpoints allow the frontend to store the counting line drawn by the user.
"""

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.jobs.segment_processing_job import process_segment_job
from app.schemas.counting_line import CountingLineCreate, CountingLineRead
from app.services.counting_line_service import (
    CountingLineValidationError,
    create_or_update_counting_line,
)
from app.services.processing_job_service import (
    get_waiting_jobs_for_session,
    reset_waiting_job_to_queued,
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
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> CountingLineRead:
    """
    Create or update the counting line for a session.

    After saving the line, any jobs waiting for the counting line are restarted.
    """

    try:
        counting_line = create_or_update_counting_line(
            db=db,
            session_id=session_id,
            line_data=line_data,
        )

        waiting_jobs = get_waiting_jobs_for_session(
            db=db,
            session_id=session_id,
        )

        for waiting_job in waiting_jobs:
            queued_job = reset_waiting_job_to_queued(
                db=db,
                processing_job=waiting_job,
            )

            background_tasks.add_task(
                process_segment_job,
                queued_job.id,
            )

        return counting_line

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