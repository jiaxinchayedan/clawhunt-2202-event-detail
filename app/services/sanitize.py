# -*- coding: utf-8 -*-
"""Whitelist HTML sanitizer for event rich text.

Allowed tags: p, img, strong, em, ul, ol, li, h3, br.
Allowed attributes: img[src] only, and src must be an absolute http/https URL.
Everything else - script/style blocks, event handlers, javascript: URLs,
unknown tags and comments - is removed.
"""
from __future__ import annotations

from html import escape
from html.parser import HTMLParser
from urllib.parse import urlparse

ALLOWED_TAGS = {"p", "img", "strong", "em", "ul", "ol", "li", "h3", "br"}
VOID_TAGS = {"img", "br"}
# Only script/style need their text content removed. Container tags such as
# object/embed/iframe are dropped as tags while their already-sanitized
# children are kept, so an unclosed embed cannot swallow the rest of the body.
DROP_CONTENT_TAGS = {"script", "style"}
MAX_HTML_LENGTH = 200_000


def _safe_image_src(value: str | None) -> str | None:
    if not value:
        return None
    candidate = value.strip()
    if not candidate:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in candidate):
        return None
    if any(ch in candidate for ch in ("\n", "\r", "\t", " ")):
        return None
    parsed = urlparse(candidate)
    if parsed.scheme.lower() not in ("http", "https"):
        return None
    if not parsed.netloc:
        return None
    return candidate


class _WhitelistParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.open_tags: list[str] = []
        self.drop_depth = 0
        self.drop_tag: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if self.drop_depth:
            if tag == self.drop_tag:
                self.drop_depth += 1
            return
        if tag in DROP_CONTENT_TAGS:
            self.drop_depth = 1
            self.drop_tag = tag
            return
        if tag not in ALLOWED_TAGS:
            return
        if tag == "br":
            self.parts.append("<br>")
            return
        if tag == "img":
            attr_map = {name.lower(): value for name, value in attrs}
            src = _safe_image_src(attr_map.get("src"))
            if src:
                self.parts.append(f'<img src="{escape(src, quote=True)}">')
            return
        self.open_tags.append(tag)
        self.parts.append(f"<{tag}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in DROP_CONTENT_TAGS:
            # <script src="x"/> is an empty element: drop the tag only, do not
            # enter content-drop mode (there is no closing tag to leave it).
            return
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if self.drop_depth:
            if tag == self.drop_tag:
                self.drop_depth -= 1
                if self.drop_depth == 0:
                    self.drop_tag = None
            return
        if tag in VOID_TAGS or tag not in ALLOWED_TAGS:
            return
        if tag in self.open_tags:
            while self.open_tags:
                current = self.open_tags.pop()
                self.parts.append(f"</{current}>")
                if current == tag:
                    break

    def handle_data(self, data: str) -> None:
        if self.drop_depth:
            return
        self.parts.append(escape(data, quote=False))

    def handle_comment(self, data: str) -> None:
        return

    def handle_decl(self, decl: str) -> None:
        return

    def handle_pi(self, data: str) -> None:
        return

    def result(self) -> str:
        while self.open_tags:
            self.parts.append(f"</{self.open_tags.pop()}>")
        return "".join(self.parts)


def sanitize_html(raw: str | None) -> str:
    """Return a safe HTML fragment; never raises on malformed input."""
    if not raw:
        return ""
    text = str(raw)
    if len(text) > MAX_HTML_LENGTH:
        text = text[:MAX_HTML_LENGTH]
    parser = _WhitelistParser()
    try:
        parser.feed(text)
        parser.close()
    except Exception:  # pragma: no cover - defensive: parser must not 500 the API
        return escape(text, quote=False)
    return parser.result()
