"""
Result schemas.

These schemas define the response returned for final session results.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class VehicleEventRead(BaseModel):
    """
    Schema returned for counted vehicle events.
    """

    id: uuid.UUID
    session_id: uuid.UUID
    video_segment_id: uuid.UUID
    processing_job_id: uuid.UUID | None
    vehicle_class: str
    track_id: int | None
    frame_index: int | None
    local_timestamp_seconds: float
    global_timestamp_seconds: float
    direction: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SessionResultsRead(BaseModel):
    """
    Session-level result response.
    """

    session_id: uuid.UUID
    total_count: int
    counts_by_class: dict[str, int]
    events: list[VehicleEventRead]