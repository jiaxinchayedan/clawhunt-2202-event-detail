# -*- coding: utf-8 -*-
"""GET /api/mini/events/{id} - event detail for the current viewer."""
from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_now, get_viewer
from app.iam.base import Viewer
from app.schemas.event import EventDetail
from app.services.events import build_event_detail, get_my_signup, get_visible_event

router = APIRouter(prefix="/api/mini/events", tags=["mini-events"])


@router.get("/{event_id}", response_model=EventDetail)
def get_event_detail(
    event_id: uuid.UUID,
    db: Session = Depends(get_db),
    viewer: Viewer = Depends(get_viewer),
    now: datetime = Depends(get_now),
) -> EventDetail:
    event = get_visible_event(db, event_id, viewer)
    if event is None:
        # Draft, soft-deleted and cross-site events are indistinguishable on
        # purpose: the same 404 body prevents enumeration.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error_code": "EVENT_NOT_FOUND", "message": "活动不存在"},
        )
    my_signup = get_my_signup(db, event_id, viewer)
    return build_event_detail(event, my_signup, viewer, now)
