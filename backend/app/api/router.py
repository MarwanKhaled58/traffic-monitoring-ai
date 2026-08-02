"""
Main API router.

This module collects all API route modules and registers them
with the FastAPI application.
"""

from fastapi import APIRouter

from app.api.routes import (
    counting_lines,
    frames,
    health,
    jobs,
    live_detection,
    results,
    sessions,
    video_segments,
)



api_router = APIRouter()

api_router.include_router(
    health.router,
    prefix="/health",
    tags=["Health"],
)
api_router.include_router(
    live_detection.router,
    prefix="/live-detection",
    tags=["Live Detection"],
)
api_router.include_router(
    sessions.router,
    prefix="/sessions",
    tags=["Sessions"],
)
api_router.include_router(
    video_segments.router,
    prefix="/sessions",
    tags=["Video Segments"],
)
api_router.include_router(
    frames.router,
    prefix="/sessions",
    tags=["Frames"],
)
api_router.include_router(
    counting_lines.router,
    prefix="/sessions",
    tags=["Counting Lines"],
)
api_router.include_router(
    jobs.router,
    prefix="/jobs",
    tags=["Jobs"],
)
api_router.include_router(
    results.router,
    prefix="/sessions",
    tags=["Results"],
)