# -*- coding: utf-8 -*-
"""Acceptance criterion 4: response JSON never contains contact keys."""
from __future__ import annotations

import json
import re
import uuid

import pytest
from pydantic import ValidationError

from app.schemas.event import EventDetail, Guest
from app.services.redact import redact_html_text
from fixtures.seed_demo import make_event, make_signup

BANNED_KEY_PARTS = ("phone", "mobile", "email", "wechat")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?86[-\s]?)?1[3-9]\d(?:[-\s]?\d{4}){2}(?!\d)"
)
LANDLINE_RE = re.compile(r"(?<!\d)0\d{2,3}[-\s]?\d{7,8}(?!\d)")
SERVICE_RE = re.compile(r"(?<!\d)400[-\s]?\d{3}[-\s]?\d{4}(?!\d)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
WECHAT_RE = re.compile(
    r"(?:微信号|微信|wechat|weixin|wx)\s*[:：=]?\s*[A-Za-z][A-Za-z0-9_-]{4,}", re.I
)


def walk_keys(value, path="$"):
    """Yield every key path in a nested JSON structure."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield f"{path}.{key}"
            yield from walk_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk_keys(child, f"{path}[{index}]")


def test_response_has_no_contact_keys(db, client, clock):
    event = make_event(
        db,
        clock.value,
        id=uuid.uuid4(),
        guests=[
            {
                "name": "虚构嘉宾",
                "title": "虚构头衔",
                "avatar_url": "https://cdn.example.test/a.png",
                "phone": "10000000000",
                "mobile": "10000000001",
                "email": "guest@example.test",
                "wechat": "demo-wechat",
                "contact_phone": "10000000002",
            }
        ],
        agenda=[{"time": "14:00", "topic": "议题", "speaker_email": "x@example.test"}],
    )
    make_signup(db, event, status="signed", waitlist_seq=None)

    response = client.get(f"/api/mini/events/{event.id}")
    assert response.status_code == 200
    body = response.json()

    offending = [
        path
        for path in walk_keys(body)
        if any(part in path.rsplit(".", 1)[-1].lower() for part in BANNED_KEY_PARTS)
    ]
    assert offending == []
    serialized = json.dumps(body, ensure_ascii=False).lower()
    assert "10000000000" not in serialized
    assert "10000000002" not in serialized
    assert "guest@example.test" not in serialized
    assert "demo-wechat" not in serialized
    # Value-layer scan: even if a key sneaks through, contact-looking values
    # must not appear anywhere in the serialized response.
    assert not PHONE_RE.search(serialized)
    assert not EMAIL_RE.search(serialized)
    assert not WECHAT_RE.search(serialized)
    assert "demo-wechat" not in serialized


def test_free_text_contacts_are_redacted(db, client, clock):
    event = make_event(
        db,
        clock.value,
        id=uuid.uuid4(),
        title="虚构活动 13800000003",
        venue_name="场地 13800000004",
        venue_note="邮箱 boss@example.test；微信号 abc12345；电话 +8613800000010；备用 138-0000-0009；座机 021-12345678；服务热线 400-800-1234",
        guests=[{"name": "嘉宾 13800000005", "title": "微信: guest_wx_123"}],
        agenda=[{"time": "14:00", "topic": "联系 13800000006"}],
        detail_html=(
            "<p>报名联系 13800000007 或 boss2@example.test</p>"
            '<img src="https://cdn.example.test/asset-20261204.png">'
        ),
    )
    body = client.get(f"/api/mini/events/{event.id}").json()
    text = json.dumps(body, ensure_ascii=False)
    assert not PHONE_RE.search(text)
    assert not LANDLINE_RE.search(text)
    assert not SERVICE_RE.search(text)
    assert not EMAIL_RE.search(text)
    assert not WECHAT_RE.search(text)
    assert "[联系方式已隐藏]" in text
    assert "虚构活动" in body["title"]
    assert 'https://cdn.example.test/asset-20261204.png' in body["detail_html"]


def test_redact_html_preserves_attributes():
    html = (
        "<p>联系 13800000007</p>"
        '<img src="https://cdn.example.test/13800000008.png">'
    )
    cleaned = redact_html_text(html)
    assert "13800000007" not in cleaned
    assert "[联系方式已隐藏]" in cleaned
    assert 'src="https://cdn.example.test/13800000008.png"' in cleaned


def test_guest_schema_rejects_extra_contact_fields():
    with pytest.raises(ValidationError):
        Guest(name="虚构", phone="10000000000")


def test_event_detail_schema_rejects_extra_contact_fields():
    base = {
        "id": uuid.uuid4(),
        "title": "t",
        "gallery": [],
        "detail_html": "",
        "start_at": "2026-03-01T00:00:00Z",
        "end_at": "2026-03-02T00:00:00Z",
        "event_type": "salon",
        "access_level": "public",
        "capacity": 1,
        "confirmed_count": 0,
        "remaining": 1,
        "waitlist_enabled": False,
        "waitlist_count": 0,
        "guests": [],
        "agenda": [],
        "signup_state": "can_signup",
        "signup_state_label": "立即报名",
    }
    with pytest.raises(ValidationError):
        EventDetail(**base, contact_email="x@example.test")
