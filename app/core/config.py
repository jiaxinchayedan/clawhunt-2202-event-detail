# -*- coding: utf-8 -*-
"""Runtime configuration loaded exclusively from environment variables.

Secrets and database URLs must never be committed to the repository.
See `.env.example` for the supported variable names.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    app_env: str
    iam_mode: str


def load_settings() -> Settings:
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres@127.0.0.1:5432/demo2202",
        ),
        app_env=os.getenv("APP_ENV", "local"),
        iam_mode=os.getenv("IAM_MODE", "stub"),
    )


settings = load_settings()
