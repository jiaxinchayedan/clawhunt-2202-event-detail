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

from app.db.session import SessionLocal  # noqa: E402
from fixtures.seed_demo import seed_demo  # noqa: E402


def main() -> None:
    now = datetime.now(timezone.utc)
    with SessionLocal() as session:
        ids = seed_demo(session, now)
        session.commit()
    print("seeded fictional events:")
    for key, value in ids.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
