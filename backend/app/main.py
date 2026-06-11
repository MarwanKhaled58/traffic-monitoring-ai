"""
Application entry point for Traffic Monitoring AI backend.

This file is intentionally kept small.

Responsibilities:
- Create the FastAPI application instance.
- Register API routers.
- Define basic API metadata.
"""

from fastapi import FastAPI

from app.api.router import api_router


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    """

    app = FastAPI(
        title="Traffic Monitoring AI API",
        description="Backend API for counting vehicles from uploaded road videos.",
        version="0.1.0",
    )

    app.include_router(api_router)

    return app


app = create_app()