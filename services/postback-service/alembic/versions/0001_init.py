"""create conversions table

Revision ID: 0001
Revises:
Create Date: 2026-06-17

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'conversions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('click_id', sa.String(length=255), nullable=False),
        sa.Column('order_id', sa.String(length=255), nullable=False),
        sa.Column('publisher_id', sa.Integer(), nullable=False),
        sa.Column('campaign_id', sa.Integer(), nullable=False),
        sa.Column('tracking_token', sa.String(length=255), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('currency', sa.String(length=10), nullable=False),
        sa.Column('payout', sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column('ip', sa.String(length=50), nullable=True),
        sa.Column('user_agent', sa.String(length=500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_conversions_click_id', 'conversions', ['click_id'], unique=True)
    op.create_index('ix_conversions_order_id', 'conversions', ['order_id'], unique=False)
    op.create_index('ix_conversions_publisher_id', 'conversions', ['publisher_id'], unique=False)
    op.create_index('ix_conversions_campaign_id', 'conversions', ['campaign_id'], unique=False)
    op.create_index('ix_conversions_publisher_campaign', 'conversions', ['publisher_id', 'campaign_id'], unique=False)
    op.create_index('ix_conversions_status_created', 'conversions', ['status', 'created_at'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_conversions_status_created', table_name='conversions')
    op.drop_index('ix_conversions_publisher_campaign', table_name='conversions')
    op.drop_index('ix_conversions_campaign_id', table_name='conversions')
    op.drop_index('ix_conversions_publisher_id', table_name='conversions')
    op.drop_index('ix_conversions_order_id', table_name='conversions')
    op.drop_index('ix_conversions_click_id', table_name='conversions')
    op.drop_table('conversions')
