"""
Health check routes.

This module contains lightweight endpoints used to verify that
the backend application is running.
"""

from fastapi import APIRouter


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