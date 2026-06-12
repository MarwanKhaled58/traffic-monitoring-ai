"""
Session schemas.

These Pydantic models define request and response shapes for recording sessions.
"""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SessionBase(BaseModel):
    """
    Shared fields for a recording session.
    """

    project_name: str | None = Field(
        default=None,
        max_length=255,
        description="Optional project name for this counting session.",
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
        description="Optional description for this counting session.",
    )

    recording_mode: Literal["single_video", "segmented"] = Field(
        default="segmented",
        description="Recording mode. MVP default is segmented recording.",
    )

    processing_strategy: Literal["process_after_upload", "process_on_upload"] = Field(
        default="process_on_upload",
        description="Defines when video segments should be processed.",
    )

    total_duration_seconds: int = Field(
        default=3600,
        ge=1,
        description="Total planned recording duration in seconds.",
    )

    segment_duration_seconds: int = Field(
        default=900,
        ge=1,
        description="Duration of each video segment in seconds.",
    )

    expected_segments_count: int = Field(
        default=4,
        ge=1,
        description="Expected number of uploaded video segments.",
    )

    boundary_overlap_seconds: int = Field(
        default=5,
        ge=0,
        description="Overlap duration used to reduce double-counting across segments.",
    )

    boundary_policy: Literal["none", "overlap_and_ignore_boundary"] = Field(
        default="overlap_and_ignore_boundary",
        description="Policy used later during result aggregation near segment boundaries.",
    )

    @model_validator(mode="after")
    def validate_segment_settings(self) -> "SessionBase":
        """
        Validate segmented recording settings.
        """

        if self.recording_mode == "segmented":
            calculated_segments = (
                self.total_duration_seconds + self.segment_duration_seconds - 1
            ) // self.segment_duration_seconds

            if self.expected_segments_count != calculated_segments:
                raise ValueError(
                    "expected_segments_count must match total_duration_seconds "
                    "divided by segment_duration_seconds."
                )

            if self.boundary_overlap_seconds >= self.segment_duration_seconds:
                raise ValueError(
                    "boundary_overlap_seconds must be smaller than "
                    "segment_duration_seconds."
                )

        return self


class SessionCreate(SessionBase):
    """
    Schema used when creating a new recording session.
    """

    pass


class SessionRead(SessionBase):
    """
    Schema returned when reading a recording session.
    """

    id: uuid.UUID
    status: str
    received_segments_count: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)