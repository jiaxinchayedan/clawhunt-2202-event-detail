# -*- coding: utf-8 -*-
"""Contact redaction for free-text fields.

The response schema blocks contact *keys*; this module covers contact *values*
that may appear inside titles, venue notes, guest names/titles, agenda topics,
rich text or rejection notes. It is deliberately narrow and idempotent.
"""
from __future__ import annotations

import re

REDACTED = "[联系方式已隐藏]"

PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
WECHAT_RE = re.compile(
    r"(?:wechat|weixin|微信)\s*[:：=]?\s*[A-Za-z][A-Za-z0-9_-]{4,}", re.I
)
WX_RE = re.compile(r"\bwx\s*[:：=]\s*[A-Za-z][A-Za-z0-9_-]{4,}", re.I)


def redact_contact_text(value: str | None) -> str | None:
    if not isinstance(value, str) or not value:
        return value
    cleaned = PHONE_RE.sub(REDACTED, value)
    cleaned = EMAIL_RE.sub(REDACTED, cleaned)
    cleaned = WECHAT_RE.sub(REDACTED, cleaned)
    cleaned = WX_RE.sub(REDACTED, cleaned)
    return cleaned
