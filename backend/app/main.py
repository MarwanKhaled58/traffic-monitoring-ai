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
from app.core.config import get_settings


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    """

    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        description=settings.APP_DESCRIPTION,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
    )

    app.include_router(api_router, prefix=settings.API_PREFIX)

    return app


app = create_app()