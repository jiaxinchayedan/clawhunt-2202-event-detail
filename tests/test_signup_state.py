# -*- coding: utf-8 -*-
"""Acceptance criterion 1: one test case per signup_state (10 states)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.iam.base import Viewer
from app.iam.stub import ORG_ID, SITE_A, USER_A_MEMBER
from app.models.event import Event
from app.services.signup_state import (
    STATE_LABELS,
    SignupState,
    decide_signup_state,
    remaining_seats,
)

NOW = datetime(2026, 3, 1, 2, 0, 0, tzinfo=timezone.utc)


def make_event(**overrides) -> Event:
    data = {
        "org_id": ORG_ID,
        "site_id": SITE_A,
        "created_by": USER_A_MEMBER,
        "title": "t",
        "gallery": [],
        "detail_html": "",
        "start_at": NOW + timedelta(days=1),
        "end_at": NOW + timedelta(days=1, hours=2),
        "signup_start_at": NOW - timedelta(days=1),
        "signup_end_at": NOW + timedelta(hours=12),
        "event_type": "salon",
        "access_level": "public",
        "capacity": 10,
        "confirmed_count": 0,
        "waitlist_enabled": False,
        "waitlist_count": 0,
        "guests": [],
        "agenda": [],
        "recap_published": False,
        "status": "published",
    }
    data.update(overrides)
    return Event(**data)


def make_viewer(verified: bool = True) -> Viewer:
    return Viewer(
        user_id=USER_A_MEMBER,
        site_id=SITE_A,
        is_authenticated=True,
        is_member_verified=verified,
    )


def signup(status: str, note: str | None = None) -> SimpleNamespace:
    return SimpleNamespace(status=status, last_reject_note=note)


CASES = [
    (
        "ended",
        dict(end_at=NOW - timedelta(seconds=1)),
        None,
        True,
        SignupState.ENDED,
    ),
    (
        "not_open",
        dict(signup_start_at=NOW + timedelta(hours=1)),
        None,
        True,
        SignupState.NOT_OPEN,
    ),
    (
        "closed",
        dict(signup_end_at=NOW),
        None,
        True,
        SignupState.CLOSED,
    ),
    (
        "need_auth",
        dict(access_level="member"),
        None,
        False,
        SignupState.NEED_AUTH,
    ),
    ("signed", {}, signup("signed"), True, SignupState.SIGNED),
    ("waitlisted", {}, signup("waitlisted"), True, SignupState.WAITLISTED),
    ("reviewing", {}, signup("reviewing"), True, SignupState.REVIEWING),
    ("can_signup", {}, None, True, SignupState.CAN_SIGNUP),
    (
        "can_waitlist",
        dict(capacity=1, confirmed_count=1, waitlist_enabled=True),
        None,
        True,
        SignupState.CAN_WAITLIST,
    ),
    (
        "full",
        dict(capacity=1, confirmed_count=1, waitlist_enabled=False),
        None,
        True,
        SignupState.FULL,
    ),
]


@pytest.mark.parametrize(
    "case_name,event_overrides,my_signup,verified,expected",
    CASES,
    ids=[case[0] for case in CASES],
)
def test_each_signup_state_has_a_case(
    case_name, event_overrides, my_signup, verified, expected
):
    event = make_event(**event_overrides)
    decision = decide_signup_state(event, my_signup, make_viewer(verified), NOW)
    assert decision.state == expected
    assert decision.label == STATE_LABELS[expected]
    assert decision.label.strip()


def test_cases_cover_all_ten_states():
    covered = {case[4] for case in CASES}
    assert covered == set(SignupState)


def test_state_labels_cover_every_state():
    assert set(STATE_LABELS) == set(SignupState)
    assert all(label.strip() for label in STATE_LABELS.values())


EXPECTED_LABELS = {
    SignupState.ENDED: "已结束",
    SignupState.NOT_OPEN: "报名未开始",
    SignupState.CLOSED: "报名已截止",
    SignupState.NEED_AUTH: "完成会员认证后可报名",
    SignupState.SIGNED: "已报名",
    SignupState.WAITLISTED: "候补中",
    SignupState.REVIEWING: "审核中",
    SignupState.CAN_SIGNUP: "立即报名",
    SignupState.CAN_WAITLIST: "加入候补",
    SignupState.FULL: "名额已满",
}


@pytest.mark.parametrize(
    "state,label", list(EXPECTED_LABELS.items()), ids=[s.value for s in EXPECTED_LABELS]
)
def test_label_literals(state, label):
    """Literal assertions stop a wrong label from being self-certified."""
    assert STATE_LABELS[state] == label


CONFLICTS = [
    (
        "ended_beats_signed",
        dict(end_at=NOW - timedelta(seconds=1)),
        signup("signed"),
        True,
        SignupState.ENDED,
    ),
    (
        "closed_beats_need_auth",
        dict(signup_end_at=NOW, access_level="member"),
        None,
        False,
        SignupState.CLOSED,
    ),
    (
        "not_open_beats_need_auth",
        dict(signup_start_at=NOW + timedelta(hours=1), access_level="member"),
        None,
        False,
        SignupState.NOT_OPEN,
    ),
    (
        "need_auth_beats_signed",
        dict(access_level="member"),
        signup("signed"),
        False,
        SignupState.NEED_AUTH,
    ),
    (
        "signed_beats_full",
        dict(capacity=1, confirmed_count=1),
        signup("signed"),
        True,
        SignupState.SIGNED,
    ),
    (
        "waitlisted_beats_full",
        dict(capacity=1, confirmed_count=1),
        signup("waitlisted"),
        True,
        SignupState.WAITLISTED,
    ),
    (
        "reviewing_beats_full",
        dict(capacity=1, confirmed_count=1),
        signup("reviewing"),
        True,
        SignupState.REVIEWING,
    ),
    (
        "can_signup_beats_waitlist",
        dict(capacity=2, confirmed_count=0, waitlist_enabled=True),
        None,
        True,
        SignupState.CAN_SIGNUP,
    ),
]


@pytest.mark.parametrize(
    "name,event_overrides,my_signup,verified,expected",
    CONFLICTS,
    ids=[case[0] for case in CONFLICTS],
)
def test_priority_conflicts_are_locked(name, event_overrides, my_signup, verified, expected):
    event = make_event(**event_overrides)
    decision = decide_signup_state(event, my_signup, make_viewer(verified), NOW)
    assert decision.state is expected
    assert decision.label == EXPECTED_LABELS[expected]


def test_boundary_signup_start_second_is_open():
    event = make_event(signup_start_at=NOW)
    decision = decide_signup_state(event, None, make_viewer(), NOW)
    assert decision.state is SignupState.CAN_SIGNUP


def test_boundary_signup_end_second_is_closed():
    event = make_event(signup_end_at=NOW)
    decision = decide_signup_state(event, None, make_viewer(), NOW)
    assert decision.state is SignupState.CLOSED


def test_boundary_event_end_second_is_ended():
    event = make_event(end_at=NOW)
    decision = decide_signup_state(event, None, make_viewer(), NOW)
    assert decision.state is SignupState.ENDED


def test_rejected_user_can_reapply_with_note():
    event = make_event(capacity=3, confirmed_count=1)
    decision = decide_signup_state(
        event, signup("rejected", "名额已满，下次优先"), make_viewer(), NOW
    )
    assert decision.state is SignupState.CAN_SIGNUP
    assert decision.last_reject_note == "名额已满，下次优先"


def test_non_public_event_needs_verified_member():
    event = make_event(access_level="closed_door", capacity=5)
    decision = decide_signup_state(event, None, make_viewer(verified=False), NOW)
    assert decision.state is SignupState.NEED_AUTH


def test_unknown_access_level_is_treated_as_non_public():
    """access_level is an open string; anything other than public needs auth."""
    event = make_event(access_level="internal_preview", capacity=5)
    decision = decide_signup_state(event, None, make_viewer(verified=False), NOW)
    assert decision.state is SignupState.NEED_AUTH


def test_access_level_public_is_case_insensitive():
    event = make_event(access_level="Public", capacity=5)
    decision = decide_signup_state(event, None, make_viewer(verified=False), NOW)
    assert decision.state is SignupState.CAN_SIGNUP


def test_unknown_signup_status_is_treated_as_no_active_signup():
    event = make_event(capacity=5)
    decision = decide_signup_state(event, signup("pending"), make_viewer(), NOW)
    assert decision.state is SignupState.CAN_SIGNUP


def test_remaining_never_negative():
    event = make_event(capacity=2, confirmed_count=5)
    assert remaining_seats(event) == 0
    assert decide_signup_state(event, None, make_viewer(), NOW).state is SignupState.FULL
