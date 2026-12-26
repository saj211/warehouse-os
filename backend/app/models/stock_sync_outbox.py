import uuid

from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    Uuid,
    String,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Text,
    Numeric,
    func,
    Index,
    CheckConstraint
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class StockSyncOutbox(Base):

    __tablename__ = "stock_sync_outbox"

    __table_args__ = (

        ForeignKeyConstraint(
            ["organization_id", "connection_id"],
            [
                "woocommerce_connections.organization_id",
                "woocommerce_connections.id"
            ],
            ondelete="CASCADE",
            name="fk_stock_outbox_connection_org"
        ),

        CheckConstraint(
            "status IN ('pending', 'processing', 'synced', 'failed')",
            name="ck_stock_outbox_status"
        ),

        CheckConstraint(
            "quantity >= 0",
            name="ck_stock_outbox_quantity_nonnegative"
        ),

        Index(
            "ix_stock_outbox_status_created",
            "status",
            "created_at"
        ),

        Index(
            "ix_stock_outbox_org_connection",
            "organization_id",
            "connection_id"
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

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False
    )

    warehouse_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("warehouses.id", ondelete="RESTRICT"),
        nullable=False
    )

    stock_movement_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("stock_movements.id", ondelete="SET NULL"),
        nullable=True
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="pending",
        server_default="pending"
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

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
