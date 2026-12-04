# -*- coding: utf-8 -*-
"""Local IAM stub for S2-IAM integration point.

The production system injects the real viewer from S2-IAM (identity, role and
data-scope module). Until that work order is online, this stub maps a small set
of fictional bearer tokens to a `Viewer`. The README documents the exact
replacement point: `app/iam/stub.py::viewer_from_request`.
"""
from __future__ import annotations

import uuid

from fastapi import HTTPException, Request, status

from app.core.config import settings
from app.iam.base import Viewer

ORG_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")
SITE_A = uuid.UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
SITE_B = uuid.UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")

USER_A_MEMBER = uuid.UUID("a0000000-0000-4000-8000-000000000001")
USER_A_UNVERIFIED = uuid.UUID("a0000000-0000-4000-8000-000000000002")
USER_B_MEMBER = uuid.UUID("b0000000-0000-4000-8000-000000000001")

DEMO_TOKENS: dict[str, Viewer] = {
    "demo-site-a-token": Viewer(
        user_id=USER_A_MEMBER,
        site_id=SITE_A,
        is_authenticated=True,
        is_member_verified=True,
    ),
    "demo-unverified-token": Viewer(
        user_id=USER_A_UNVERIFIED,
        site_id=SITE_A,
        is_authenticated=True,
        is_member_verified=False,
    ),
    "demo-site-b-token": Viewer(
        user_id=USER_B_MEMBER,
        site_id=SITE_B,
        is_authenticated=True,
        is_member_verified=True,
    ),
}


def _bearer_token(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def viewer_from_request(request: Request) -> Viewer:
    """Resolve a viewer; anonymous requests remain readable for public events."""
    token = _bearer_token(request)
    if token is None:
        # X-Site-Id is a local/test convenience only. In any real deployment
        # the site must come from the authenticated S2-IAM session, never from
        # a client-controlled header.
        raw_site = (
            request.headers.get("x-site-id")
            if settings.app_env in ("local", "test")
            else None
        )
        site_id = SITE_A
        if raw_site:
            try:
                site_id = uuid.UUID(raw_site)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error_code": "INVALID_SITE", "message": "站点标识无效"},
                )
        return Viewer(
            user_id=None, site_id=site_id, is_authenticated=False, is_member_verified=False
        )
    viewer = DEMO_TOKENS.get(token)
    if viewer is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "INVALID_TOKEN", "message": "登录状态无效"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return viewer
