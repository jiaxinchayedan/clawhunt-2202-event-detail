# -*- coding: utf-8 -*-
"""Acceptance criterion 3 and API behaviour for GET /api/mini/events/{id}."""
from __future__ import annotations

import uuid
from datetime import timedelta

import pytest

from app.api.deps import get_viewer
from app.iam.base import Viewer
from app.iam.stub import SITE_A, SITE_B, USER_A_MEMBER
from fixtures.seed_demo import make_event, make_signup


def _create_three_invisible(db, now):
    draft = make_event(db, now, id=uuid.uuid4(), title="draft", status="draft")
    deleted = make_event(
        db, now, id=uuid.uuid4(), title="deleted", deleted_at=now
    )
    other_site = make_event(
        db, now, id=uuid.uuid4(), title="other", site_id=SITE_B
    )
    return [draft, deleted, other_site]


def test_invisible_events_return_same_404(db, client, clock):
    events = _create_three_invisible(db, clock.value)
    bodies = []
    for event in events:
        response = client.get(f"/api/mini/events/{event.id}")
        assert response.status_code == 404
        bodies.append(response.json())
    assert all(body["detail"]["error_code"] == "EVENT_NOT_FOUND" for body in bodies)
    assert bodies[0] == bodies[1] == bodies[2]


def test_public_event_returns_full_detail(db, client, clock):
    gallery = [f"https://cdn.example.test/g/{i}.png" for i in range(12)]
    event = make_event(
        db,
        clock.value,
        id=uuid.uuid4(),
        title="虚构活动：详情字段",
        gallery=gallery,
        capacity=3,
        confirmed_count=1,
        waitlist_enabled=True,
        waitlist_count=2,
        guests=[
            {
                "name": "虚构嘉宾",
                "title": "虚构头衔",
                "avatar_url": "https://cdn.example.test/a.png",
                "phone": "13800000000",
                "email": "guest@example.test",
                "wechat": "demo-wechat",
            }
        ],
    )
    response = client.get(f"/api/mini/events/{event.id}")
    assert response.status_code == 200
    body = response.json()

    assert body["id"] == str(event.id)
    assert body["title"] == "虚构活动：详情字段"
    assert body["gallery"] == gallery[:9]
    assert body["remaining"] == 2
    assert body["capacity"] == 3
    assert body["confirmed_count"] == 1
    assert body["waitlist_enabled"] is True
    assert body["waitlist_count"] == 2
    assert body["signup_state"] == "can_signup"
    assert body["signup_state_label"] == "立即报名"
    assert body["guests"][0] == {
        "name": "虚构嘉宾",
        "title": "虚构头衔",
        "avatar_url": "https://cdn.example.test/a.png",
    }
    assert body["agenda"][0]["topic"] == "虚构议题一"
    assert body["my_signup"] is None


def test_closed_event_returns_200_with_closed_state(db, client, clock):
    event = make_event(
        db, clock.value, id=uuid.uuid4(), signup_end_at=clock.value
    )
    response = client.get(f"/api/mini/events/{event.id}")
    assert response.status_code == 200
    assert response.json()["signup_state"] == "closed"


def test_signed_viewer_sees_signed_state(db, client, clock):
    event = make_event(db, clock.value, id=uuid.uuid4(), capacity=5)
    make_signup(db, event, status="signed")
    response = client.get(f"/api/mini/events/{event.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["signup_state"] == "signed"
    assert body["signup_state_label"] == "已报名"
    assert body["my_signup"]["status"] == "signed"


def test_rejected_viewer_can_reapply_with_note(db, client, clock):
    event = make_event(db, clock.value, id=uuid.uuid4(), capacity=3, confirmed_count=0)
    make_signup(
        db,
        event,
        status="rejected",
        last_reject_note="上次名额已满，欢迎再次报名",
    )
    response = client.get(f"/api/mini/events/{event.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["signup_state"] == "can_signup"
    assert body["last_reject_note"] == "上次名额已满，欢迎再次报名"
    assert body["my_signup"]["status"] == "rejected"


def test_rejected_viewer_gets_no_note_when_full(db, client, clock):
    event = make_event(
        db,
        clock.value,
        id=uuid.uuid4(),
        capacity=1,
        confirmed_count=1,
        waitlist_enabled=True,
    )
    make_signup(db, event, status="rejected", last_reject_note="历史拒绝原因")
    response = client.get(f"/api/mini/events/{event.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["signup_state"] == "can_waitlist"
    assert body["last_reject_note"] is None


def test_unverified_viewer_needs_auth_for_member_event(db, client, clock):
    from app.main import app

    event = make_event(
        db, clock.value, id=uuid.uuid4(), access_level="member", capacity=5
    )
    app.dependency_overrides[get_viewer] = lambda: Viewer(
        user_id=USER_A_MEMBER,
        site_id=SITE_A,
        is_authenticated=True,
        is_member_verified=False,
    )
    response = client.get(f"/api/mini/events/{event.id}")
    assert response.status_code == 200
    assert response.json()["signup_state"] == "need_auth"


def test_ended_event_returns_sanitized_recap(db, client, clock):
    event = make_event(
        db,
        clock.value,
        id=uuid.uuid4(),
        start_at=clock.value - timedelta(days=2),
        end_at=clock.value - timedelta(hours=1),
        recap_published=True,
        recap_html="<h3>回顾</h3><p>虚构内容</p><script>alert(1)</script>",
    )
    response = client.get(f"/api/mini/events/{event.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["signup_state"] == "ended"
    assert body["recap"] is not None
    assert "<h3>回顾</h3>" in body["recap"]["html"]
    assert "script" not in body["recap"]["html"].lower()


def test_detail_html_is_sanitized_on_read(db, client, clock):
    event = make_event(
        db,
        clock.value,
        id=uuid.uuid4(),
        detail_html='<p>安全</p><script>alert(1)</script><img src="x" onerror="y()">',
    )
    response = client.get(f"/api/mini/events/{event.id}")
    assert response.status_code == 200
    html = response.json()["detail_html"]
    assert "<script" not in html.lower()
    assert "onerror" not in html.lower()
    assert "<p>安全</p>" in html


def test_media_urls_are_validated(db, client, clock):
    event = make_event(
        db,
        clock.value,
        id=uuid.uuid4(),
        cover_url="javascript:alert(1)",
        gallery=[
            "https://cdn.example.test/ok.png",
            "javascript:alert(2)",
            "http://127.0.0.1/private.png",
            "http://169.254.169.254/latest/meta-data",
        ],
        guests=[{"name": "虚构嘉宾", "avatar_url": "http://127.0.0.1/a.png"}],
    )
    body = client.get(f"/api/mini/events/{event.id}").json()
    assert body["cover_url"] is None
    assert body["gallery"] == ["https://cdn.example.test/ok.png"]
    assert body["guests"][0]["avatar_url"] is None


@pytest.mark.parametrize(
    "ended,recap_published,recap_html",
    [
        (True, False, "<p>回顾</p>"),
        (False, True, "<p>回顾</p>"),
        (True, True, ""),
        (True, True, "   "),
    ],
    ids=["not_published", "not_ended", "empty_html", "whitespace_html"],
)
def test_recap_requires_ended_published_and_nonempty(
    db, client, clock, ended, recap_published, recap_html
):
    kwargs = {"recap_published": recap_published, "recap_html": recap_html}
    if ended:
        kwargs["start_at"] = clock.value - timedelta(days=2)
        kwargs["end_at"] = clock.value - timedelta(hours=1)
    event = make_event(db, clock.value, id=uuid.uuid4(), **kwargs)
    body = client.get(f"/api/mini/events/{event.id}").json()
    assert body["recap"] is None
