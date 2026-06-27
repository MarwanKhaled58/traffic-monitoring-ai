"""
Database initialization module.

This module will be used later to create database tables during development.
"""

from app.db.base import Base
from app.db.session import engine

# Import models so they are registered with Base.metadata.
from app.models import (
    CountSummary,
    CountingLine,
    MonitoringSession,
    ProcessingJob,
    VehicleEvent,
    VideoSegment,
)  # noqa: F401


def init_database() -> None:
    """
    Initialize database tables.

    This will be useful after ORM models are created.
    """

    Base.metadata.create_all(bind=engine)