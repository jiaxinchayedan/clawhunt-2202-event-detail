# -*- coding: utf-8 -*-
"""Acceptance criterion 2: script tags and onerror attributes are stripped."""
from __future__ import annotations

import re

from app.services.sanitize import ALLOWED_TAGS, sanitize_html


def test_strip_script_and_onerror():
    raw = (
        '<p onclick="steal()">Hello <strong>world</strong>'
        "<script>alert(1)</script>"
        '<img src="https://cdn.example.test/a.png" onerror="alert(2)">'
        '<img src="javascript:alert(3)">'
        '<iframe src="https://evil.example.test"></iframe>'
        "</p>"
    )
    cleaned = sanitize_html(raw)

    assert "<script" not in cleaned.lower()
    assert "onerror" not in cleaned.lower()
    assert "javascript:" not in cleaned.lower()
    assert "<iframe" not in cleaned.lower()
    assert "alert(1)" not in cleaned
    assert "alert(3)" not in cleaned
    assert '<img src="https://cdn.example.test/a.png">' in cleaned
    assert "<p>Hello <strong>world</strong>" in cleaned


def test_all_allowed_tags_survive():
    raw = (
        "<p>p</p><strong>s</strong><em>e</em><ul><li>u</li></ul>"
        "<ol><li>o</li></ol><h3>h</h3>line<br>next"
        '<img src="https://cdn.example.test/b.png">'
    )
    cleaned = sanitize_html(raw)
    for tag in ALLOWED_TAGS:
        assert f"<{tag}" in cleaned


def test_all_allowed_tags_survive_with_exact_output():
    raw = (
        "<p>p</p><strong>s</strong><em>e</em><ul><li>u</li></ul>"
        "<ol><li>o</li></ol><h3>h</h3>line<br>next"
        '<img src="https://cdn.example.test/b.png">'
    )
    expected = (
        "<p>p</p><strong>s</strong><em>e</em><ul><li>u</li></ul>"
        "<ol><li>o</li></ol><h3>h</h3>line<br>next"
        '<img src="https://cdn.example.test/b.png">'
    )
    assert sanitize_html(raw) == expected


def test_unknown_tags_removed_but_text_kept():
    cleaned = sanitize_html("<div><span>保留文字</span></div>")
    assert "保留文字" in cleaned
    assert "<div" not in cleaned
    assert "<span" not in cleaned


def test_style_block_and_comments_removed():
    cleaned = sanitize_html("<style>body{display:none}</style><!-- secret --><p>ok</p>")
    assert "display:none" not in cleaned
    assert "secret" not in cleaned
    assert cleaned == "<p>ok</p>"


def test_text_is_escaped():
    cleaned = sanitize_html("<p>5 < 6 & 7 > 4</p>")
    assert "&lt;" in cleaned
    assert "&amp;" in cleaned
    assert "< 6" not in cleaned


def test_malformed_html_does_not_raise():
    cleaned = sanitize_html("<p><strong>unclosed<img src='https://x.test/a.png'>")
    assert isinstance(cleaned, str)
    assert "<strong>" in cleaned


def test_self_closing_script_does_not_swallow_following_content():
    cleaned = sanitize_html(
        '<p>before</p><script src="x"/><p>after</p>'
    )
    assert "<p>before</p>" in cleaned
    assert "<p>after</p>" in cleaned


def test_unclosed_embed_does_not_swallow_following_content():
    cleaned = sanitize_html(
        '<object data="x"></object><embed src="y"><p>after</p>'
    )
    assert "<p>after</p>" in cleaned


def test_control_characters_in_image_src_are_rejected():
    cleaned = sanitize_html('<img src="https://x.test/a.png\x00">')
    assert "<img" not in cleaned


def test_html_comments_cannot_smuggle_event_handlers():
    payloads = [
        '<!-- --><img src="https://x.test/a.png" onerror="alert(1)">',
        '<!--><img src="https://x.test/a.png" onerror="alert(1)">',
        '<!--<img src="https://x.test/a.png" onerror="alert(1)">-->',
        '<!--[if IE]><img src=x onerror=alert(1)><![endif]--><p>ok</p>',
        '<!--><script>alert(1)</script><p>ok</p>',
    ]
    for raw in payloads:
        cleaned = sanitize_html(raw)
        assert "<script" not in cleaned.lower()
        assert "onerror" not in cleaned.lower()
        assert "onclick" not in cleaned.lower()
        assert not re.search(r"\son[a-z]+\s*=", cleaned.lower())


def test_every_event_handler_attribute_is_stripped():
    cleaned = sanitize_html(
        '<p onclick="a()" onmouseover="b()" onfocus="c()">x</p>'
        '<img src="https://x.test/a.png" onload="d()" onerror="e()">'
    )
    assert "<p>x</p>" in cleaned
    assert '<img src="https://x.test/a.png">' in cleaned
    assert not re.search(r"\son[a-z]+\s*=", cleaned.lower())


def test_entity_encoded_markup_is_escaped_not_executed():
    payloads = [
        "&lt;script&gt;alert(1)&lt;/script&gt;",
        "&amp;lt;script&amp;gt;alert(1)&amp;lt;/script&amp;gt;",
        "&#60;script&#62;alert(1)&#60;/script&#62;",
    ]
    for raw in payloads:
        cleaned = sanitize_html(raw)
        assert "<script" not in cleaned.lower()
        assert cleaned.startswith("&lt;") or "&amp;lt;" in cleaned or "&lt;" in cleaned


def test_data_url_image_is_dropped():
    cleaned = sanitize_html('<img src="data:image/png;base64,AAAA">')
    assert "<img" not in cleaned


def test_private_ip_and_credential_image_urls_are_rejected():
    for src in (
        "http://127.0.0.1/a.png",
        "http://169.254.169.254/latest/meta-data",
        "http://localhost/a.png",
        "http://localhost./a.png",
        "http://127.1/a.png",
        "http://0177.0.0.1/a.png",
        "http://2130706433/a.png",
        "http://0x7f000001/a.png",
        "https://user:pass@cdn.example.test/a.png",
    ):
        cleaned = sanitize_html(f'<img src="{src}">')
        assert "<img" not in cleaned, src
