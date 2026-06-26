"""
Processing job schemas.

These schemas define API response data for background processing jobs.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProcessingJobRead(BaseModel):
    """
    Schema returned when reading a processing job.
    """

    id: uuid.UUID
    session_id: uuid.UUID
    video_segment_id: uuid.UUID | None
    job_type: str
    status: str
    error_message: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)