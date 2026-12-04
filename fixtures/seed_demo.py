# -*- coding: utf-8 -*-
"""Fictional demo data only - no real personal or company information."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.iam.stub import ORG_ID, SITE_A, SITE_B, USER_A_MEMBER
from app.models.event import Event, EventSignup

EVENT_PUBLIC = uuid.UUID("e0000000-0000-4000-8000-000000000001")
EVENT_CLOSED_DOOR = uuid.UUID("e0000000-0000-4000-8000-000000000002")
EVENT_DRAFT = uuid.UUID("e0000000-0000-4000-8000-000000000003")
EVENT_DELETED = uuid.UUID("e0000000-0000-4000-8000-000000000004")
EVENT_OTHER_SITE = uuid.UUID("e0000000-0000-4000-8000-000000000005")
EVENT_ENDED = uuid.UUID("e0000000-0000-4000-8000-000000000006")
EVENT_SIGNED = uuid.UUID("e0000000-0000-4000-8000-000000000007")


def _base_event(now: datetime, **overrides) -> dict:
    data = {
        "org_id": ORG_ID,
        "site_id": SITE_A,
        "created_by": USER_A_MEMBER,
        "title": "虚构活动：产业资源对接沙龙",
        "cover_url": "https://cdn.example.test/covers/demo.png",
        "gallery": ["https://cdn.example.test/g/1.png", "https://cdn.example.test/g/2.png"],
        "detail_html": "<p>这是虚构的活动介绍。</p>",
        "start_at": now + timedelta(days=1),
        "end_at": now + timedelta(days=1, hours=2),
        "signup_start_at": now - timedelta(days=1),
        "signup_end_at": now + timedelta(hours=12),
        "venue_name": "虚构场地 A",
        "venue_note": "虚构备注：地铁站步行 5 分钟",
        "event_type": "salon",
        "access_level": "public",
        "capacity": 10,
        "confirmed_count": 0,
        "waitlist_enabled": False,
        "waitlist_count": 0,
        "guests": [
            {"name": "虚构嘉宾甲", "title": "虚构头衔", "avatar_url": "https://cdn.example.test/a/1.png"}
        ],
        "agenda": [{"time": "14:00", "topic": "虚构议题一"}, {"time": "15:00", "topic": "虚构议题二"}],
        "recap_html": None,
        "recap_published": False,
        "status": "published",
        "published_at": now - timedelta(days=1),
        "deleted_at": None,
    }
    data.update(overrides)
    return data


def make_event(session: Session, now: datetime, **overrides) -> Event:
    event = Event(**_base_event(now, **overrides))
    session.add(event)
    session.flush()
    return event


def make_signup(session: Session, event: Event, **overrides) -> EventSignup:
    data = {
        "org_id": event.org_id,
        "site_id": event.site_id,
        "created_by": USER_A_MEMBER,
        "event_id": event.id,
        "user_id": USER_A_MEMBER,
        "status": "signed",
        "waitlist_seq": None,
        "last_reject_note": None,
        "deleted_at": None,
    }
    data.update(overrides)
    signup = EventSignup(**data)
    session.add(signup)
    session.flush()
    return signup


def seed_demo(session: Session, now: datetime) -> dict[str, uuid.UUID]:
    """Insert the fictional dataset used by README/curl demos."""
    make_event(
        session,
        now,
        id=EVENT_PUBLIC,
        title="虚构活动：会员开放日",
        capacity=2,
        confirmed_count=0,
        waitlist_enabled=True,
        detail_html='<p>欢迎参加</p><script>alert(1)</script><p onclick="x()">议程见下</p>',
    )
    make_event(
        session,
        now,
        id=EVENT_CLOSED_DOOR,
        title="虚构活动：闭门资源对接会",
        access_level="member",
        capacity=1,
        confirmed_count=0,
    )
    make_event(session, now, id=EVENT_DRAFT, title="虚构活动：草稿", status="draft")
    make_event(
        session,
        now,
        id=EVENT_DELETED,
        title="虚构活动：已删除",
        deleted_at=now - timedelta(hours=1),
    )
    make_event(
        session,
        now,
        id=EVENT_OTHER_SITE,
        title="虚构活动：他站活动",
        site_id=SITE_B,
        org_id=ORG_ID,
    )
    make_event(
        session,
        now,
        id=EVENT_ENDED,
        title="虚构活动：已结束回顾",
        start_at=now - timedelta(days=2),
        end_at=now - timedelta(days=1),
        recap_published=True,
        recap_html="<h3>回顾</h3><p>虚构回顾内容</p>",
    )
    signed = make_event(
        session, now, id=EVENT_SIGNED, title="虚构活动：已报名示例", capacity=5
    )
    make_signup(session, signed, status="signed")
    session.flush()
    return {
        "public": EVENT_PUBLIC,
        "closed_door": EVENT_CLOSED_DOOR,
        "draft": EVENT_DRAFT,
        "deleted": EVENT_DELETED,
        "other_site": EVENT_OTHER_SITE,
        "ended": EVENT_ENDED,
        "signed": EVENT_SIGNED,
    }
