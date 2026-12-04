# -*- coding: utf-8 -*-
"""Deterministic signup_state decision table.

Priority (first match wins):
  ended -> not_open -> closed -> need_auth
        -> signed / waitlisted / reviewing
        -> can_signup -> can_waitlist -> full

The function is pure: no database access, no clock access, no side effects.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any

from app.iam.base import Viewer


class SignupState(str, Enum):
    ENDED = "ended"
    NOT_OPEN = "not_open"
    CLOSED = "closed"
    NEED_AUTH = "need_auth"
    SIGNED = "signed"
    WAITLISTED = "waitlisted"
    REVIEWING = "reviewing"
    CAN_SIGNUP = "can_signup"
    CAN_WAITLIST = "can_waitlist"
    FULL = "full"


STATE_LABELS: dict[SignupState, str] = {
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

MY_SIGNUP_STATES = {
    "signed": SignupState.SIGNED,
    "waitlisted": SignupState.WAITLISTED,
    "reviewing": SignupState.REVIEWING,
}

PUBLIC_ACCESS_LEVEL = "public"


@dataclass(frozen=True)
class SignupDecision:
    state: SignupState
    label: str
    last_reject_note: str | None = None


def remaining_seats(event: Any) -> int:
    """Seats left, clamped at zero. Single source used by both response and state."""
    return max(int(event.capacity or 0) - int(event.confirmed_count or 0), 0)


def decide_signup_state(
    event: Any,
    my_signup: Any | None,
    viewer: Viewer,
    now: datetime,
) -> SignupDecision:
    """Return the first applicable state and its Chinese button label.

    Boundary rules (documented in docs/signup_state_decision_table.md):
      * 报名开始当秒即可报名: now < signup_start_at -> not_open
      * 报名截止当秒即 closed: now >= signup_end_at -> closed
      * 活动结束当秒即 ended: now >= end_at -> ended
    """
    if now >= event.end_at:
        return SignupDecision(SignupState.ENDED, STATE_LABELS[SignupState.ENDED])

    if event.signup_start_at is not None and now < event.signup_start_at:
        return SignupDecision(SignupState.NOT_OPEN, STATE_LABELS[SignupState.NOT_OPEN])

    if event.signup_end_at is not None and now >= event.signup_end_at:
        return SignupDecision(SignupState.CLOSED, STATE_LABELS[SignupState.CLOSED])

    access_level = str(event.access_level or "").strip().lower()
    if access_level != PUBLIC_ACCESS_LEVEL and not viewer.is_member_verified:
        return SignupDecision(SignupState.NEED_AUTH, STATE_LABELS[SignupState.NEED_AUTH])

    if my_signup is not None and my_signup.status in MY_SIGNUP_STATES:
        state = MY_SIGNUP_STATES[my_signup.status]
        return SignupDecision(state, STATE_LABELS[state])

    if remaining_seats(event) > 0:
        note = None
        if my_signup is not None and my_signup.status == "rejected":
            note = my_signup.last_reject_note
        return SignupDecision(SignupState.CAN_SIGNUP, STATE_LABELS[SignupState.CAN_SIGNUP], note)

    if event.waitlist_enabled:
        return SignupDecision(
            SignupState.CAN_WAITLIST, STATE_LABELS[SignupState.CAN_WAITLIST]
        )

    return SignupDecision(SignupState.FULL, STATE_LABELS[SignupState.FULL])
