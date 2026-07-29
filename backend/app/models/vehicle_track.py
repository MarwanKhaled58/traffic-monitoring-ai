"""
Vehicle track database model.

A vehicle track represents one unique tracked vehicle observed inside
a video segment.

Unlike VehicleEvent, this model does not require a counting-line crossing.
It stores the vehicle's movement summary so it can later be classified as
moving or parked and deduplicated across segments.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class VehicleTrack(Base):
    """
    SQLAlchemy model for one analyzed vehicle track.
    """

    __tablename__ = "vehicle_tracks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    video_segment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("video_segments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    processing_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("processing_jobs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    segment_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        index=True,
    )

    source_track_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    vehicle_class: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
        index=True,
    )

    motion_status: Mapped[str] = mapped_column(
        String(length=20),
        nullable=False,
        index=True,
    )

    first_frame: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    last_frame: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    tracked_frames_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    first_timestamp_seconds: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    last_timestamp_seconds: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    first_center_x: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    first_center_y: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    last_center_x: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    last_center_y: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    total_distance_pixels: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )

    displacement_pixels: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )

    bbox_x1: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    bbox_y1: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    bbox_x2: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    bbox_y2: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    is_duplicate: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )

    duplicate_of_track_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("vehicle_tracks.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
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
    