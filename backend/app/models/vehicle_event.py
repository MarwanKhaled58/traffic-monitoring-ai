"""
Vehicle event database model.

A vehicle event represents one counted crossing event.

Important:
This table stores only counted events, not every frame detection.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class VehicleEvent(Base):
    """
    SQLAlchemy model for counted vehicle crossing events.
    """

    __tablename__ = "vehicle_events"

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

    vehicle_class: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
        index=True,
    )

    track_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    frame_index: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    local_timestamp_seconds: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    global_timestamp_seconds: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        index=True,
    )

    direction: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )