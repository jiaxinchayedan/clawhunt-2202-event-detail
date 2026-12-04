# -*- coding: utf-8 -*-
"""Response contract: exact field set, ISO-8601 offsets and waitlist payload."""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest

from fixtures.seed_demo import make_event, make_signup

EXPECTED_FIELDS = {
    "id",
    "title",
    "cover_url",
    "gallery",
    "detail_html",
    "start_at",
    "end_at",
    "signup_start_at",
    "signup_end_at",
    "venue_name",
    "venue_note",
    "event_type",
    "access_level",
    "capacity",
    "confirmed_count",
    "remaining",
    "waitlist_enabled",
    "waitlist_count",
    "guests",
    "agenda",
    "recap",
    "my_signup",
    "signup_state",
    "signup_state_label",
    "last_reject_note",
}


def test_response_field_set_is_stable(db, client, clock):
    event = make_event(db, clock.value, id=uuid.uuid4())
    body = client.get(f"/api/mini/events/{event.id}").json()
    assert set(body) == EXPECTED_FIELDS


def test_datetimes_are_timezone_aware_iso8601(db, client, clock):
    event = make_event(db, clock.value, id=uuid.uuid4())
    body = client.get(f"/api/mini/events/{event.id}").json()
    for field in ("start_at", "end_at", "signup_start_at", "signup_end_at"):
        parsed = datetime.fromisoformat(body[field].replace("Z", "+00:00"))
        assert parsed.tzinfo is not None
        assert parsed.utcoffset() is not None


def test_waitlisted_user_payload_keeps_sequence(db, client, clock):
    event = make_event(
        db, clock.value, id=uuid.uuid4(), capacity=1, confirmed_count=1, waitlist_enabled=True
    )
    make_signup(db, event, status="waitlisted", waitlist_seq=7)
    body = client.get(f"/api/mini/events/{event.id}").json()
    assert body["signup_state"] == "waitlisted"
    assert body["my_signup"] == {
        "id": body["my_signup"]["id"],
        "status": "waitlisted",
        "waitlist_seq": 7,
    }
    assert body["remaining"] == 0


def test_guest_and_agenda_shapes(db, client, clock):
    event = make_event(
        db,
        clock.value,
        id=uuid.uuid4(),
        guests=[{"name": "虚构嘉宾", "title": "虚构头衔", "avatar_url": "https://cdn.example.test/a.png"}],
        agenda=[{"time": "09:30", "topic": "开场"}],
    )
    body = client.get(f"/api/mini/events/{event.id}").json()
    assert set(body["guests"][0]) == {"name", "title", "avatar_url"}
    assert set(body["agenda"][0]) == {"time", "topic"}


def test_iam_stub_fails_closed_outside_local(monkeypatch):
    import app.api.deps as deps
    from app.core.config import Settings

    monkeypatch.setattr(
        deps,
        "settings",
        Settings(database_url="postgresql+psycopg://x/y", app_env="production"),
    )
    with pytest.raises(RuntimeError):
        deps.get_viewer(object())
