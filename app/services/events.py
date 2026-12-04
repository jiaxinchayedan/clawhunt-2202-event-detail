# -*- coding: utf-8 -*-
"""Read-side service: one aggregate query for the event plus the viewer's signup."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.iam.base import Viewer
from app.models.event import Event, EventSignup
from app.schemas.event import AgendaItem, EventDetail, Guest, MySignup, Recap
from app.services.redact import redact_contact_text, redact_html_text
from app.services.sanitize import sanitize_html, validate_media_url
from app.services.signup_state import decide_signup_state, remaining_seats

MAX_GALLERY = 9


def get_visible_event(db: Session, event_id: uuid.UUID, viewer: Viewer) -> Event | None:
    """Published + not soft-deleted + same site; everything else is a 404."""
    stmt = select(Event).where(
        Event.id == event_id,
        Event.site_id == viewer.site_id,
        Event.status == "published",
        Event.deleted_at.is_(None),
    )
    return db.scalar(stmt)


def get_my_signup(db: Session, event_id: uuid.UUID, viewer: Viewer) -> EventSignup | None:
    if viewer.user_id is None:
        return None
    stmt = (
        select(EventSignup)
        .where(
            EventSignup.event_id == event_id,
            EventSignup.user_id == viewer.user_id,
            EventSignup.site_id == viewer.site_id,
            EventSignup.deleted_at.is_(None),
        )
        .order_by(EventSignup.created_at.desc(), EventSignup.id.desc())
        .limit(1)
    )
    return db.scalar(stmt)


def _clean_gallery(raw: object) -> list[str]:
    if not isinstance(raw, list):
        return []
    gallery: list[str] = []
    for item in raw:
        url = validate_media_url(item) if isinstance(item, str) else None
        if url:
            gallery.append(url)
    return gallery[:MAX_GALLERY]


def _clean_guests(raw: object) -> list[Guest]:
    if not isinstance(raw, list):
        return []
    guests: list[Guest] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not name:
            continue
        guests.append(
            Guest(
                name=redact_contact_text(str(name)) or "",
                title=(
                    redact_contact_text(str(item["title"]))
                    if item.get("title") is not None
                    else None
                ),
                avatar_url=validate_media_url(item.get("avatar_url")),
            )
        )
    return guests


def _clean_agenda(raw: object) -> list[AgendaItem]:
    if not isinstance(raw, list):
        return []
    agenda: list[AgendaItem] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        time_value = item.get("time")
        topic = item.get("topic")
        if time_value is None or topic is None:
            continue
        agenda.append(
            AgendaItem(time=str(time_value), topic=redact_contact_text(str(topic)) or "")
        )
    return agenda


def build_event_detail(
    event: Event,
    my_signup: EventSignup | None,
    viewer: Viewer,
    now: datetime,
) -> EventDetail:
    decision = decide_signup_state(event, my_signup, viewer, now)
    recap = None
    if (
        now >= event.end_at
        and event.recap_published
        and event.recap_html
    ):
        recap_html = redact_html_text(sanitize_html(event.recap_html)).strip()
        if recap_html:
            recap = Recap(html=recap_html)

    return EventDetail(
        id=event.id,
        title=redact_contact_text(event.title) or "",
        cover_url=validate_media_url(event.cover_url),
        gallery=_clean_gallery(event.gallery),
        detail_html=redact_html_text(sanitize_html(event.detail_html)) or "",
        start_at=event.start_at,
        end_at=event.end_at,
        signup_start_at=event.signup_start_at,
        signup_end_at=event.signup_end_at,
        venue_name=redact_contact_text(event.venue_name),
        venue_note=redact_contact_text(event.venue_note),
        event_type=event.event_type,
        access_level=event.access_level,
        capacity=event.capacity,
        confirmed_count=event.confirmed_count,
        remaining=remaining_seats(event),
        waitlist_enabled=event.waitlist_enabled,
        waitlist_count=event.waitlist_count,
        guests=_clean_guests(event.guests),
        agenda=_clean_agenda(event.agenda),
        recap=recap,
        my_signup=(
            MySignup(
                id=my_signup.id,
                status=my_signup.status,
                waitlist_seq=my_signup.waitlist_seq,
            )
            if my_signup is not None
            else None
        ),
        signup_state=decision.state,
        signup_state_label=decision.label,
        last_reject_note=redact_contact_text(decision.last_reject_note),
    )
