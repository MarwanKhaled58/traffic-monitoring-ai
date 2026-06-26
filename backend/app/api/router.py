"""
Main API router.

This module collects all API route modules and registers them
with the FastAPI application.
"""

from fastapi import APIRouter

from app.api.routes import health, sessions, video_segments, frames, counting_lines, jobs



api_router = APIRouter()

api_router.include_router(
    health.router,
    prefix="/health",
    tags=["Health"],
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