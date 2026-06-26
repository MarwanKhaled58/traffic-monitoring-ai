"""
Video segment schemas.

These schemas define response shapes for uploaded video segments.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict
from app.schemas.processing_job import ProcessingJobRead


class VideoSegmentRead(BaseModel):
    """
    Schema returned after uploading a video segment.
    """

    id: uuid.UUID
    session_id: uuid.UUID
    segment_index: int
    segment_start_time_seconds: int
    segment_end_time_seconds: int
    original_filename: str
    stored_filename: str
    file_path: str
    content_type: str | None
    file_size_bytes: int
    status: str
    processing_status: str
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)
class VideoSegmentUploadResponse(BaseModel):
    """
    Response returned after uploading a video segment.

    It includes:
    - saved video segment metadata
    - created processing job metadata
    """

    video_segment: VideoSegmentRead
    processing_job: ProcessingJobRead
    
    