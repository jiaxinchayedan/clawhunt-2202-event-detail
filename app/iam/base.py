# -*- coding: utf-8 -*-
"""Viewer identity contract shared by the real IAM module and the local stub."""
from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class Viewer:
    user_id: uuid.UUID | None
    site_id: uuid.UUID
    is_authenticated: bool
    is_member_verified: bool
