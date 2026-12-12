from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.agents import router as agents_router
from app.api.analytics import router as analytics_router
from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.history import router as history_router
from app.api.notes import router as notes_router
from app.api.tickets import router as tickets_router
from app.core.errors import register_exception_handlers

STATIC_DIR = Path(
    os.getenv("STATIC_DIR", str(Path(__file__).resolve().parent.parent / "static"))
)


def create_app() -> FastAPI:
    app = FastAPI(title="Ticket Tracker", docs_url=None, redoc_url=None, openapi_url=None)
    register_exception_handlers(app)
    app.include_router(analytics_router, prefix="/api")
    app.include_router(agents_router, prefix="/api")
    app.include_router(auth_router, prefix="/api")
    app.include_router(health_router, prefix="/api")
    app.include_router(tickets_router, prefix="/api")
    app.include_router(history_router, prefix="/api")
    app.include_router(notes_router, prefix="/api")

    assets_dir = STATIC_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    index_file = STATIC_DIR / "index.html"

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404)
        if not index_file.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(index_file)

    return app


app = create_app()
