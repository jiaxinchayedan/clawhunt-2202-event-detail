# -*- coding: utf-8 -*-
"""Shared test fixtures.

Tests run against a real PostgreSQL 16 database. The database itself is created
on demand from TEST_DATABASE_URL (default: local demo cluster on port 55432).
Each test runs in a transaction that is rolled back, so tests are isolated.
"""
from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.db.base import Base
from app.iam.base import Viewer
from app.iam.stub import ORG_ID, SITE_A, USER_A_MEMBER
import app.models.event  # noqa: F401 - register tables on Base.metadata

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres@127.0.0.1:5432/demo2202_test",
)
TEST_ADMIN_URL = os.getenv(
    "TEST_ADMIN_URL", "postgresql://postgres@127.0.0.1:5432/postgres"
)


def _ensure_database() -> None:
    target = make_url(TEST_DATABASE_URL)
    if "test" not in (target.database or "").lower():
        raise RuntimeError(
            f"refusing to drop/create non-test database: {target.database!r}"
        )
    admin = make_url(TEST_ADMIN_URL)
    with psycopg.connect(
        host=admin.host,
        port=admin.port or 5432,
        user=admin.username,
        password=admin.password,
        dbname=admin.database,
        autocommit=True,
    ) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (target.database,)
        ).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{target.database}"')


@pytest.fixture(scope="session")
def engine():
    _ensure_database()
    eng = create_engine(TEST_DATABASE_URL, pool_pre_ping=True, future=True)
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def db(engine):
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, expire_on_commit=False)
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@dataclass
class FakeClock:
    value: datetime

    def set(self, value: datetime) -> None:
        self.value = value


@pytest.fixture()
def frozen_now() -> datetime:
    return datetime(2026, 3, 1, 2, 0, 0, tzinfo=timezone.utc)


@pytest.fixture()
def clock(frozen_now: datetime) -> FakeClock:
    return FakeClock(frozen_now)


@pytest.fixture()
def viewer() -> Viewer:
    return Viewer(
        user_id=USER_A_MEMBER,
        site_id=SITE_A,
        is_authenticated=True,
        is_member_verified=True,
    )


@pytest.fixture()
def client(db: Session, viewer: Viewer, clock: FakeClock):
    from app.api.deps import get_db, get_now, get_viewer
    from app.main import app

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_now] = lambda: clock.value
    app.dependency_overrides[get_viewer] = lambda: viewer
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def org_id() -> uuid.UUID:
    return ORG_ID
