"""
Recording session database model.

A monitoring session represents one complete vehicle-counting workflow.

For the segmented recording workflow:
- One session represents the full recording duration, for example 1 hour.
- The full recording is divided into smaller video segments, for example 4 parts.
- Each segment can be uploaded and processed independently.
- Final results are aggregated at the session level.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MonitoringSession(Base):
    """
    SQLAlchemy model for the sessions table.
    """

    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    project_name: Mapped[str | None] = mapped_column(
        String(length=255),
        nullable=True,
    )

    description: Mapped[str | None] = mapped_column(
        String(length=1000),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
        default="created",
        index=True,
    )

    recording_mode: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
        default="segmented",
    )

    processing_strategy: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
        default="process_on_upload",
    )

    total_duration_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=3600,
    )

    segment_duration_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=900,
    )

    expected_segments_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=4,
    )

    received_segments_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    boundary_overlap_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=5,
    )

    boundary_policy: Mapped[str] = mapped_column(
        String(length=100),
        nullable=False,
        default="overlap_and_ignore_boundary",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )