"""init campaign schema

Revision ID: 0001_init
Revises:
Create Date: 2026-06-17

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE TYPE campaign_status AS ENUM ('draft', 'active', 'paused', 'ended')")
    op.execute("CREATE TYPE campaign_visibility AS ENUM ('public', 'private')")
    op.execute("CREATE TYPE payout_type AS ENUM ('cpa', 'cpl', 'cpc', 'revshare')")
    op.execute("CREATE TYPE application_status AS ENUM ('pending', 'approved', 'rejected')")

    op.create_table(
        "campaigns",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("advertiser_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.Enum("draft", "active", "paused", "ended", name="campaign_status", create_type=False), nullable=False, server_default="draft"),
        sa.Column("visibility", sa.Enum("public", "private", name="campaign_visibility", create_type=False), nullable=False, server_default="public"),
        sa.Column("payout_type", sa.Enum("cpa", "cpl", "cpc", "revshare", name="payout_type", create_type=False), nullable=False, server_default="cpa"),
        sa.Column("payout_value", sa.Numeric(14, 4), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="USD"),
        sa.Column("allowed_traffic_types", sa.Text(), nullable=True),
        sa.Column("geo_whitelist", sa.Text(), nullable=True),
        sa.Column("destination_url", sa.String(length=2048), nullable=False),
        sa.Column("daily_cap", sa.Integer(), nullable=True),
        sa.Column("total_cap", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_campaigns_advertiser_id", "campaigns", ["advertiser_id"])
    op.create_index("ix_campaigns_status", "campaigns", ["status"])

    op.create_table(
        "publisher_campaign_mappings",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        sa.Column("publisher_id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("campaign_id", sa.UUID(as_uuid=True), sa.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.Enum("pending", "approved", "rejected", name="application_status", create_type=False), nullable=False, server_default="pending"),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("website_url", sa.String(length=2048), nullable=True),
        sa.Column("tracking_token", sa.String(length=64), nullable=True),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("publisher_id", "campaign_id", name="uq_publisher_campaign"),
        sa.UniqueConstraint("tracking_token", name="uq_tracking_token"),
    )
    op.create_index("ix_publisher_campaign_mappings_publisher_id", "publisher_campaign_mappings", ["publisher_id"])
    op.create_index("ix_publisher_campaign_mappings_campaign_id", "publisher_campaign_mappings", ["campaign_id"])
    op.create_index("ix_publisher_campaign_mappings_status", "publisher_campaign_mappings", ["status"])
    op.create_index("ix_publisher_campaign_mappings_tracking_token", "publisher_campaign_mappings", ["tracking_token"])


def downgrade() -> None:
    op.drop_index("ix_publisher_campaign_mappings_tracking_token", table_name="publisher_campaign_mappings")
    op.drop_index("ix_publisher_campaign_mappings_status", table_name="publisher_campaign_mappings")
    op.drop_index("ix_publisher_campaign_mappings_campaign_id", table_name="publisher_campaign_mappings")
    op.drop_index("ix_publisher_campaign_mappings_publisher_id", table_name="publisher_campaign_mappings")
    op.drop_table("publisher_campaign_mappings")
    op.drop_index("ix_campaigns_status", table_name="campaigns")
    op.drop_index("ix_campaigns_advertiser_id", table_name="campaigns")
    op.drop_table("campaigns")
    op.execute("DROP TYPE IF EXISTS application_status")
    op.execute("DROP TYPE IF EXISTS payout_type")
    op.execute("DROP TYPE IF EXISTS campaign_visibility")
    op.execute("DROP TYPE IF EXISTS campaign_status")
