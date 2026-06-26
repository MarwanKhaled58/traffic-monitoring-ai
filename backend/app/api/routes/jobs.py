"""
Processing job API routes.

These endpoints allow the frontend to check background job status.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.processing_job import ProcessingJobRead
from app.services.processing_job_service import (
    ProcessingJobNotFoundError,
    get_processing_job,
)


router = APIRouter()


@router.get(
    "/{job_id}",
    response_model=ProcessingJobRead,
)
def read_processing_job(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ProcessingJobRead:
    """
    Get processing job status by ID.
    """

    try:
        return get_processing_job(
            db=db,
            job_id=job_id,
        )

    except ProcessingJobNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )