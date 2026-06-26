"""
Processing job service layer.

This module contains database operations related to processing jobs.
"""

import uuid

from sqlalchemy.orm import Session

from app.models.processing_job import ProcessingJob


class ProcessingJobNotFoundError(Exception):
    """
    Raised when a processing job cannot be found.
    """


def create_segment_processing_job(
    db: Session,
    session_id: uuid.UUID,
    video_segment_id: uuid.UUID,
) -> ProcessingJob:
    """
    Create a queued processing job for a video segment.
    """

    processing_job = ProcessingJob(
        session_id=session_id,
        video_segment_id=video_segment_id,
        job_type="segment_processing",
        status="queued",
    )

    db.add(processing_job)
    db.commit()
    db.refresh(processing_job)

    return processing_job


def get_processing_job(
    db: Session,
    job_id: uuid.UUID,
) -> ProcessingJob:
    """
    Get a processing job by ID.
    """

    processing_job = db.get(ProcessingJob, job_id)

    if processing_job is None:
        raise ProcessingJobNotFoundError("Processing job not found.")

    return processing_job