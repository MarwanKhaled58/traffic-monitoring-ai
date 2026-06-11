"""
Health check routes.

This module contains lightweight endpoints used to verify that
the backend application and its dependencies are running.
"""

from fastapi import APIRouter, status

from app.db.session import check_database_connection


router = APIRouter()


@router.get("/")
def health_check() -> dict:
    """
    Return basic backend health status.
    """

    return {
        "status": "ok",
        "service": "Traffic Monitoring AI Backend",
        "version": "0.1.0",
    }


@router.get("/db", status_code=status.HTTP_200_OK)
def database_health_check() -> dict:
    """
    Check database connectivity.
    """

    is_connected = check_database_connection()

    return {
        "database": "connected" if is_connected else "disconnected",
    }