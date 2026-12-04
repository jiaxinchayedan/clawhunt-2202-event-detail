# -*- coding: utf-8 -*-
"""Response schemas.

`extra="forbid"` is deliberate: any accidental contact field (phone/mobile/
email/wechat) fails validation instead of leaking to the client. Guests are
restricted to the three public fields required by the work order.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.services.signup_state import SignupState


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Guest(StrictModel):
    name: str
    title: str | None = None
    avatar_url: str | None = None


class AgendaItem(StrictModel):
    time: str
    topic: str


class Recap(StrictModel):
    html: str


class MySignup(StrictModel):
    id: uuid.UUID
    status: str
    waitlist_seq: int | None = None


class EventDetail(StrictModel):
    id: uuid.UUID
    title: str
    cover_url: str | None = None
    gallery: list[str] = Field(default_factory=list, max_length=9)
    detail_html: str
    start_at: datetime
    end_at: datetime
    signup_start_at: datetime | None = None
    signup_end_at: datetime | None = None
    venue_name: str | None = None
    venue_note: str | None = None
    event_type: str
    access_level: str
    capacity: int
    confirmed_count: int
    remaining: int
    waitlist_enabled: bool
    waitlist_count: int
    guests: list[Guest] = Field(default_factory=list)
    agenda: list[AgendaItem] = Field(default_factory=list)
    recap: Recap | None = None
    my_signup: MySignup | None = None
    signup_state: SignupState
    signup_state_label: str
    last_reject_note: str | None = None
