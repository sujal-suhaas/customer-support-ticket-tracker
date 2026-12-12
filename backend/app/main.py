from __future__ import annotations

from fastapi import FastAPI

from app.api.health import router as health_router
from app.core.errors import register_exception_handlers


def create_app() -> FastAPI:
    app = FastAPI(title="Ticket Tracker", docs_url=None, redoc_url=None, openapi_url=None)
    register_exception_handlers(app)
    app.include_router(health_router, prefix="/api")
    return app


app = create_app()
