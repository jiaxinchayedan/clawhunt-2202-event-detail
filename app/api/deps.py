# -*- coding: utf-8 -*-
"""FastAPI dependencies: clock override point, viewer and database session."""
from __future__ import annotations

from datetime import datetime

from fastapi import Request

from app.core.clock import now_utc
from app.core.config import settings
from app.db.session import get_db
from app.iam.base import Viewer
from app.iam.stub import viewer_from_request


def get_now() -> datetime:
    return now_utc()


def get_viewer(request: Request) -> Viewer:
    # Fail fast outside local/test: the stub's demo tokens must never become a
    # production authentication path when S2-IAM is not wired yet.
    if settings.iam_mode == "stub" and settings.app_env not in ("local", "test"):
        raise RuntimeError("IAM stub is not allowed when APP_ENV is not local/test")
    return viewer_from_request(request)


__all__ = ["get_db", "get_now", "get_viewer"]
