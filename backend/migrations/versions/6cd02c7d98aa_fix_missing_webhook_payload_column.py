"""ensure webhook payload column exists

Revision ID: generated_revision_id
Revises: 19f5229fc7a3

19f5229fc7a3 already adds this column, so on a fresh database this
migration must do nothing. The revision ID is kept so that databases
which already ran it stay consistent.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "generated_revision_id"
down_revision = "19f5229fc7a3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("webhook_events")}
    if "payload" in columns:
        return
    op.add_column("webhook_events", sa.Column(
        "payload", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")))


def downgrade() -> None:
    # The column belongs to 19f5229fc7a3, which drops it.
    pass
