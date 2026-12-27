
"""prepare webhook processing

Revision ID: 19f5229fc7a3
Revises: f6142d37f3a0
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "19f5229fc7a3"
down_revision = "f6142d37f3a0"
branch_labels = None
depends_on = None


def upgrade() -> None:

    # 1. Add payload as nullable
    op.add_column(
        "webhook_events",
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=True
        )
    )

    # 2. Backfill existing webhook events
    op.execute("""
        UPDATE webhook_events
        SET payload = '{}'::jsonb
        WHERE payload IS NULL
    """)

    # 3. Enforce NOT NULL
    op.alter_column(
        "webhook_events",
        "payload",
        existing_type=postgresql.JSONB(),
        nullable=False
    )

    # 4. Add webhook_secret as nullable
    op.add_column(
        "woocommerce_connections",
        sa.Column(
            "webhook_secret",
            sa.Text(),
            nullable=True
        )
    )

    # 5. Backfill existing connections with unique temporary secrets.
    # Replace these with real WooCommerce webhook secrets before use.
    op.execute("""
        UPDATE woocommerce_connections
        SET webhook_secret = gen_random_uuid()::text
        WHERE webhook_secret IS NULL
    """)

    # 6. Enforce NOT NULL
    op.alter_column(
        "woocommerce_connections",
        "webhook_secret",
        existing_type=sa.Text(),
        nullable=False
    )

    # 7. Add purchase order status index
    op.create_index(
        "ix_purchase_orders_org_status",
        "purchase_orders",
        ["organization_id", "status"],
        unique=False
    )


def downgrade() -> None:

    op.drop_index(
        "ix_purchase_orders_org_status",
        table_name="purchase_orders"
    )

    op.drop_column(
        "woocommerce_connections",
        "webhook_secret"
    )

    op.drop_column(
        "webhook_events",
        "payload"
    )
