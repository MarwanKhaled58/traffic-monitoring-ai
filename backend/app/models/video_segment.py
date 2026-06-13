"""
Video segment database model.

A video segment represents one uploaded part of a full recording session.

Example:
- Session duration: 1 hour
- Segment duration: 15 minutes
- Expected segments: 4
"""

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class VideoSegment(Base):
    """
    SQLAlchemy model for uploaded video segments.
    """

    __tablename__ = "video_segments"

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

    segment_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        index=True,
    )

    segment_start_time_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    segment_end_time_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    original_filename: Mapped[str] = mapped_column(
        String(length=255),
        nullable=False,
    )

    stored_filename: Mapped[str] = mapped_column(
        String(length=255),
        nullable=False,
    )

    file_path: Mapped[str] = mapped_column(
        String(length=1000),
        nullable=False,
    )

    content_type: Mapped[str | None] = mapped_column(
        String(length=100),
        nullable=True,
    )

    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
        default="uploaded",
        index=True,
    )

    processing_status: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
        default="queued",
        index=True,
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )