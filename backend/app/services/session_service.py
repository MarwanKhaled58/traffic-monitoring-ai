"""
Session service layer.

This module contains business logic related to monitoring sessions.

Routes should not directly contain database creation logic.
Keeping this logic here makes the code easier to test, reuse, and maintain.
"""

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.session import MonitoringSession
from app.schemas.session import SessionCreate


def create_monitoring_session(
    db: Session,
    session_data: SessionCreate,
) -> MonitoringSession:
    """
    Create a new monitoring session.

    Args:
        db: Active database session.
        session_data: Validated session creation data.

    Returns:
        MonitoringSession: The created database session record.

    Raises:
        SQLAlchemyError: If database insertion fails.
    """

    session_values = session_data.model_dump()

    monitoring_session = MonitoringSession(
        **session_values,
        status="created",
        received_segments_count=0,
    )

    try:
        db.add(monitoring_session)
        db.commit()
        db.refresh(monitoring_session)

        return monitoring_session

    except SQLAlchemyError:
        db.rollback()
        raise