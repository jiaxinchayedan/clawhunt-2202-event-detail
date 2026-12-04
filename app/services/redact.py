# -*- coding: utf-8 -*-
"""Contact redaction for free-text fields.

The response schema blocks contact *keys*; this module covers contact *values*
that may appear inside titles, venue notes, guest names/titles, agenda topics,
rich text or rejection notes. It is deliberately narrow and idempotent.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser

REDACTED = "[联系方式已隐藏]"

PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?86[-\s]?)?1[3-9]\d(?:[-\s]?\d{4}){2}(?!\d)"
)
LANDLINE_RE = re.compile(r"(?<!\d)0\d{2,3}[-\s]?\d{7,8}(?!\d)")
SERVICE_RE = re.compile(r"(?<!\d)400[-\s]?\d{3}[-\s]?\d{4}(?!\d)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
WECHAT_RE = re.compile(
    r"(?:微信号|微信|wechat|weixin|wx)\s*[:：=]?\s*[A-Za-z][A-Za-z0-9_-]{4,}", re.I
)


def redact_contact_text(value: str | None) -> str | None:
    if not isinstance(value, str) or not value:
        return value
    cleaned = PHONE_RE.sub(REDACTED, value)
    cleaned = LANDLINE_RE.sub(REDACTED, cleaned)
    cleaned = SERVICE_RE.sub(REDACTED, cleaned)
    cleaned = EMAIL_RE.sub(REDACTED, cleaned)
    cleaned = WECHAT_RE.sub(REDACTED, cleaned)
    return cleaned


class _TextOnlyRedactor(HTMLParser):
    """Redact text nodes while leaving already-sanitized tags/attributes intact."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        self.parts.append(self.get_starttag_text())

    def handle_startendtag(self, tag, attrs):
        self.parts.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        self.parts.append(redact_contact_text(data) or "")

    def handle_entityref(self, name):
        self.parts.append(f"&{name};")

    def handle_charref(self, name):
        self.parts.append(f"&#{name};")

    def handle_comment(self, data):
        return

    def result(self) -> str:
        return "".join(self.parts)


def redact_html_text(value: str | None) -> str:
    """Redact contact values in HTML text nodes only, never in tag attributes."""
    if not isinstance(value, str) or not value:
        return ""
    parser = _TextOnlyRedactor()
    try:
        parser.feed(value)
        parser.close()
    except Exception:  # pragma: no cover - defensive
        return redact_contact_text(value) or ""
    return parser.result()
