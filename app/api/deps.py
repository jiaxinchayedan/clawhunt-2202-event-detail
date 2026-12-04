# -*- coding: utf-8 -*-
"""FastAPI dependencies: clock override point, viewer, database session."""
from __future__ import annotations

from datetime import datetime

from fastapi import Depends

from app.core.clock import now_utc
from app.db.session import get_db
from app.iam.base import Viewer
from app.iam.stub import viewer_from_request
from fastapi import Request


def get_now() -> datetime:
    return now_utc()


def get_viewer(request: Request) -> Viewer:
    return viewer_from_request(request)


__all__ = ["get_db", "get_now", "get_viewer", "Depends"]
