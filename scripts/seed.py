# -*- coding: utf-8 -*-
"""Seed the fictional demo dataset.

Usage (from the repository root, DATABASE_URL exported):
    python scripts/seed.py
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db.session import SessionLocal, engine  # noqa: E402
from app.models.event import Event, EventSignup  # noqa: E402
from fixtures.seed_demo import seed_demo  # noqa: E402
from sqlalchemy import delete  # noqa: E402


def _database_name() -> str:
    return (engine.url.database or "").lower()


def main() -> None:
    database = _database_name()
    if "demo" not in database and "test" not in database:
        raise SystemExit(
            f"refusing to reset non-demo database: {database!r}; "
            "set DATABASE_URL to a database whose name contains demo or test"
        )
    now = datetime.now(timezone.utc)
    print(f"target database: {database}")
    with SessionLocal() as session:
        # Demo-only reset: the seed script is intentionally idempotent.
        session.execute(delete(EventSignup))
        session.execute(delete(Event))
        ids = seed_demo(session, now)
        session.commit()
    print("seeded fictional events (existing demo rows replaced):")
    for key, value in ids.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
