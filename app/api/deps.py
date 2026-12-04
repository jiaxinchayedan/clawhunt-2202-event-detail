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
    # Fail closed: the stub must never become an authentication path outside
    # local/test. Deployments must wire S2-IAM and replace this dependency.
    if settings.app_env not in ("local", "test"):
        raise RuntimeError(
            "IAM stub is only allowed when APP_ENV is local/test; wire S2-IAM first"
        )
    return viewer_from_request(request)


__all__ = ["get_db", "get_now", "get_viewer"]
