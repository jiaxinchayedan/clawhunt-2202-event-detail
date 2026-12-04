# -*- coding: utf-8 -*-
"""Hard requirement: audit columns exist and the migration rolls back cleanly."""
from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg
import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url

REPO_ROOT = Path(__file__).resolve().parents[1]
AUDIT_COLUMNS = {
    "id",
    "org_id",
    "site_id",
    "created_at",
    "created_by",
    "updated_at",
    "deleted_at",
}
ADMIN_URL = os.getenv(
    "TEST_ADMIN_URL", "postgresql://postgres@127.0.0.1:5432/postgres"
)
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres@127.0.0.1:5432/demo2202_test",
)


def _admin_connect():
    url = make_url(ADMIN_URL)
    return psycopg.connect(
        host=url.host,
        port=url.port or 5432,
        user=url.username,
        password=url.password,
        dbname=url.database,
        autocommit=True,
    )


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["ALEMBIC_DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.fixture()
def temp_database():
    name = f"demo2202_mig_{uuid.uuid4().hex[:8]}"
    with _admin_connect() as conn:
        conn.execute(f'CREATE DATABASE "{name}"')
    url = str(make_url(TEST_DATABASE_URL).set(database=name))
    try:
        yield url
    finally:
        with _admin_connect() as conn:
            conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


def _table_columns(database_url: str, table: str) -> set[str]:
    engine = create_engine(database_url, future=True)
    try:
        return {column["name"] for column in inspect(engine).get_columns(table)}
    finally:
        engine.dispose()


def _table_names(database_url: str) -> set[str]:
    engine = create_engine(database_url, future=True)
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def test_migration_upgrade_downgrade_upgrade(temp_database):
    upgrade = _run_alembic(temp_database, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr

    tables = _table_names(temp_database)
    assert {"events", "event_signups", "alembic_version"} <= tables

    for table in ("events", "event_signups"):
        columns = _table_columns(temp_database, table)
        assert AUDIT_COLUMNS <= columns, f"{table} missing {AUDIT_COLUMNS - columns}"

    downgrade = _run_alembic(temp_database, "downgrade", "-1")
    assert downgrade.returncode == 0, downgrade.stderr
    remaining = _table_names(temp_database)
    assert "events" not in remaining
    assert "event_signups" not in remaining

    reupgrade = _run_alembic(temp_database, "upgrade", "head")
    assert reupgrade.returncode == 0, reupgrade.stderr
    assert {"events", "event_signups"} <= _table_names(temp_database)


def test_event_table_has_expected_business_columns(temp_database):
    upgrade = _run_alembic(temp_database, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr
    columns = _table_columns(temp_database, "events")
    expected = {
        "title",
        "cover_url",
        "gallery",
        "detail_html",
        "start_at",
        "end_at",
        "signup_start_at",
        "signup_end_at",
        "venue_name",
        "venue_note",
        "event_type",
        "access_level",
        "capacity",
        "confirmed_count",
        "waitlist_enabled",
        "waitlist_count",
        "guests",
        "agenda",
        "recap_html",
        "recap_published",
        "status",
    }
    assert expected <= columns
