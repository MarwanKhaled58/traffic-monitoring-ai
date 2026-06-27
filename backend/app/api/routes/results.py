"""
Results API routes.

These endpoints return final and intermediate session counting results.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.results import SessionResultsRead
from app.services.result_service import (
    ResultsValidationError,
    get_session_results,
)


router = APIRouter()


@router.get(
    "/{session_id}/results",
    response_model=SessionResultsRead,
)
def read_session_results(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> SessionResultsRead:
    """
    Return aggregated count results for a monitoring session.
    """

    try:
        return get_session_results(
            db=db,
            session_id=session_id,
        )

    except ResultsValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )