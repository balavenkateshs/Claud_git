"""FastAPI application entry point."""

import logging

from fastapi import FastAPI

from app.config import get_settings

settings = get_settings()

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger("sap_institute")


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, version="0.1.0")

    @app.get("/api/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok", "environment": settings.environment}

    logger.info("Application created in %s mode", settings.environment)
    return app


app = create_app()
