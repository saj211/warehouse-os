
"""add cancelled quantity constraint

Revision ID: 1c24df563411
Revises: 7352e5769c2c
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "1c24df563411"
down_revision: Union[str, Sequence[str], None] = "7352e5769c2c"
branch_labels = None
depends_on = None


def upgrade() -> None:

    # Add cancelled quantity column.
    op.add_column(
        "purchase_order_items",
        sa.Column(
            "cancelled_quantity",
            sa.Numeric(precision=14, scale=3),
            server_default="0",
            nullable=False
        )
    )

    # Prevent negative cancelled quantities.
    op.create_check_constraint(
        "ck_po_item_cancelled_quantity",
        "purchase_order_items",
        "cancelled_quantity >= 0"
    )


def downgrade() -> None:

    # Drop constraint before dropping its column.
    op.drop_constraint(
        "ck_po_item_cancelled_quantity",
        "purchase_order_items",
        type_="check"
    )

    op.drop_column(
        "purchase_order_items",
        "cancelled_quantity"
    )
