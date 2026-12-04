"""create events and event_signups

Revision ID: 0001_event_tables
Revises:
Create Date: 2026-12-04

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_event_tables"
down_revision = None
branch_labels = None
depends_on = None

def audit_columns() -> tuple[sa.Column, ...]:
    """Fresh Column objects; a Column instance cannot belong to two tables."""
    return (
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("org_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("site_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )


def upgrade() -> None:
    op.create_table(
        "events",
        *audit_columns(),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("cover_url", sa.String(length=500), nullable=True),
        sa.Column(
            "gallery",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("detail_html", sa.Text(), nullable=False, server_default=sa.text("''")),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("signup_start_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("signup_end_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("venue_name", sa.String(length=200), nullable=True),
        sa.Column("venue_note", sa.String(length=500), nullable=True),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("access_level", sa.String(length=20), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column("confirmed_count", sa.Integer(), nullable=False),
        sa.Column("waitlist_enabled", sa.Boolean(), nullable=False),
        sa.Column("waitlist_count", sa.Integer(), nullable=False),
        sa.Column(
            "guests",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "agenda",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("recap_html", sa.Text(), nullable=True),
        sa.Column("recap_published", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("capacity >= 0", name="ck_events_capacity_non_negative"),
        sa.CheckConstraint(
            "confirmed_count >= 0", name="ck_events_confirmed_non_negative"
        ),
        sa.CheckConstraint(
            "waitlist_count >= 0", name="ck_events_waitlist_non_negative"
        ),
    )
    op.create_index("ix_events_status", "events", ["status"])
    op.create_index("ix_events_site_status", "events", ["site_id", "status"])

    op.create_table(
        "event_signups",
        *audit_columns(),
        sa.Column(
            "event_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("events.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("waitlist_seq", sa.Integer(), nullable=True),
        sa.Column("last_reject_note", sa.String(length=500), nullable=True),
    )
    op.create_index("ix_event_signups_event_id", "event_signups", ["event_id"])
    op.create_index("ix_event_signups_user_id", "event_signups", ["user_id"])
    op.create_index(
        "ix_event_signups_event_user", "event_signups", ["event_id", "user_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_event_signups_event_user", table_name="event_signups")
    op.drop_index("ix_event_signups_user_id", table_name="event_signups")
    op.drop_index("ix_event_signups_event_id", table_name="event_signups")
    op.drop_table("event_signups")
    op.drop_index("ix_events_site_status", table_name="events")
    op.drop_index("ix_events_status", table_name="events")
    op.drop_table("events")
