
"""fix missing webhook payload column

Revision ID: generated_revision_id
Revises: 19f5229fc7a3
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "generated_revision_id"
down_revision: Union[str, Sequence[str], None] = "19f5229fc7a3"
branch_labels = None
depends_on = None


def upgrade() -> None:

    # Add the column as nullable first.
    op.add_column(
        "webhook_events",
        sa.Column(
            "payload",
            postgresql.JSONB(),
            nullable=True
        )
    )

    # Populate existing records.
    op.execute("""
        UPDATE webhook_events
        SET payload = '{}'::jsonb
        WHERE payload IS NULL
    """)

    # Enforce NOT NULL.
    op.alter_column(
        "webhook_events",
        "payload",
        existing_type=postgresql.JSONB(),
        nullable=False
    )


def downgrade() -> None:

    op.drop_column(
        "webhook_events",
        "payload"
    )
