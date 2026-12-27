import uuid

from datetime import datetime

from sqlalchemy import (
    Uuid,
    String,
    DateTime,
    ForeignKeyConstraint,
    UniqueConstraint,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class ExternalOrder(Base):

    __tablename__ = "external_orders"

    __table_args__ = (

        ForeignKeyConstraint(
            ["organization_id", "connection_id"],
            [
                "woocommerce_connections.organization_id",
                "woocommerce_connections.id"
            ],
            ondelete="CASCADE",
            name="fk_external_order_connection_org"
        ),

        UniqueConstraint(
            "connection_id",
            "external_order_id",
            name="uq_external_order_connection"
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

    external_order_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="processed",
        server_default="processed"
    )

    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )