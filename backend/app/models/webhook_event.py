import uuid

from datetime import datetime

from sqlalchemy import (
    Uuid,
    String,
    DateTime,
    ForeignKeyConstraint,
    UniqueConstraint,
    func,
    Integer,
    Text
    )
from sqlalchemy.dialects.postgresql import JSONB

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class WebhookEvent(Base):

    __tablename__ = "webhook_events"

    __table_args__ = (

        ForeignKeyConstraint(
            ["organization_id", "connection_id"],
            [
                "woocommerce_connections.organization_id",
                "woocommerce_connections.id"
            ],
            ondelete="CASCADE",
            name="fk_webhook_event_connection_org"
        ),

        UniqueConstraint(
            "connection_id",
            "external_event_id",
            name="uq_webhook_connection_event"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid()
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False
    )

    connection_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False
    )

    external_event_id: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="received",
        server_default="received"
    )

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    payload: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )
    attempt_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0"
    )

    last_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    locked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    next_retry_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
