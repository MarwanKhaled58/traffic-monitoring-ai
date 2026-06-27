"""
Count summary database model.

This table stores aggregated session-level counts by vehicle class.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CountSummary(Base):
    """
    SQLAlchemy model for aggregated count summaries.
    """

    __tablename__ = "count_summaries"

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "vehicle_class",
            name="uq_count_summaries_session_vehicle_class",
        ),
    )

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

    vehicle_class: Mapped[str] = mapped_column(
        String(length=50),
        nullable=False,
        index=True,
    )

    count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )