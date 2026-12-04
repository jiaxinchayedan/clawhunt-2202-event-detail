# -*- coding: utf-8 -*-
"""FastAPI application entry point."""
from __future__ import annotations

from fastapi import FastAPI

from app.api.mini.events import router as mini_events_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="Member Space Mini Program API",
        version="1.0.0",
        description="Work order S3-MINI-050: event detail and signup_state.",
    )
    app.include_router(mini_events_router)

    @app.get("/healthz", tags=["ops"])
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
