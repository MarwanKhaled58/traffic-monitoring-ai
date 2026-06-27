"""
Processing job service layer.

This module contains database operations related to processing jobs.
"""

import uuid

from sqlalchemy import select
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


def get_waiting_jobs_for_session(
    db: Session,
    session_id: uuid.UUID,
) -> list[ProcessingJob]:
    """
    Return all jobs waiting for a counting line for a session.
    """

    waiting_jobs = db.execute(
        select(ProcessingJob).where(
            ProcessingJob.session_id == session_id,
            ProcessingJob.status == "waiting_for_counting_line",
        )
    ).scalars().all()

    return list(waiting_jobs)


def reset_waiting_job_to_queued(
    db: Session,
    processing_job: ProcessingJob,
) -> ProcessingJob:
    """
    Reset a waiting job back to queued before starting it again.
    """

    processing_job.status = "queued"
    processing_job.error_message = None

    db.add(processing_job)
    db.commit()
    db.refresh(processing_job)

    return processing_job