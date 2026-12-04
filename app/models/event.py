# -*- coding: utf-8 -*-
"""Event and event-signup tables.

Every business table carries the seven audit columns from `AuditMixin`.
Money is not stored in this work order; any future amount column must be an
integer measured in cents.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import AuditMixin, Base


class Event(Base, AuditMixin):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("capacity >= 0", name="ck_events_capacity_non_negative"),
        CheckConstraint(
            "confirmed_count >= 0", name="ck_events_confirmed_non_negative"
        ),
        CheckConstraint(
            "waitlist_count >= 0", name="ck_events_waitlist_non_negative"
        ),
        Index("ix_events_site_status", "site_id", "status"),
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    cover_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    gallery: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    detail_html: Mapped[str] = mapped_column(Text, nullable=False, default="")
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    signup_start_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    signup_end_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    venue_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    venue_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False, default="salon")
    access_level: Mapped[str] = mapped_column(
        String(20), nullable=False, default="public"
    )
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    confirmed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    waitlist_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    waitlist_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    guests: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    agenda: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    recap_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    recap_published: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="draft", index=True
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    signups: Mapped[list["EventSignup"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


class EventSignup(Base, AuditMixin):
    __tablename__ = "event_signups"
    __table_args__ = (
        Index("ix_event_signups_event_user", "event_id", "user_id"),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    waitlist_seq: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_reject_note: Mapped[str | None] = mapped_column(String(500), nullable=True)

    event: Mapped[Event] = relationship(back_populates="signups")
