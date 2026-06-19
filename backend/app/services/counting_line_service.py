"""
Counting line service layer.

This module contains business logic for creating or updating counting lines.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.counting_line import CountingLine
from app.models.session import MonitoringSession
from app.schemas.counting_line import CountingLineCreate


class CountingLineValidationError(Exception):
    """
    Raised when counting line validation fails.
    """


def create_or_update_counting_line(
    db: Session,
    session_id: uuid.UUID,
    line_data: CountingLineCreate,
) -> CountingLine:
    """
    Create or update the counting line for a session.

    Each session should have one active counting line.
    """

    monitoring_session = db.get(MonitoringSession, session_id)

    if monitoring_session is None:
        raise CountingLineValidationError("Session not found.")

    if monitoring_session.status in {"completed", "cancelled", "failed"}:
        raise CountingLineValidationError(
            "Cannot set counting line for a closed session."
        )

    existing_line = db.execute(
        select(CountingLine).where(CountingLine.session_id == session_id)
    ).scalar_one_or_none()

    try:
        if existing_line is None:
            counting_line = CountingLine(
                session_id=session_id,
                **line_data.model_dump(),
            )
            db.add(counting_line)
        else:
            counting_line = existing_line
            for field, value in line_data.model_dump().items():
                setattr(counting_line, field, value)

        if monitoring_session.status in {"created", "uploading"}:
            monitoring_session.status = "line_set"

        db.add(monitoring_session)
        db.commit()
        db.refresh(counting_line)

        return counting_line

    except SQLAlchemyError:
        db.rollback()
        raise