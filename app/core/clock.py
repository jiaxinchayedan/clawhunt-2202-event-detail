# -*- coding: utf-8 -*-
"""Single source of truth for 'now'.

All time comparisons use timezone-aware UTC datetimes. Tests freeze time by
overriding the FastAPI dependency `app.api.deps.get_now`.
"""
from __future__ import annotations

from datetime import datetime, timezone


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
