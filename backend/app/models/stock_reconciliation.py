import uuid

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Uuid,
    String,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    Text,
    Integer,
    Index,
    func,
    CheckConstraint
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class StockReconciliation(Base):

    __tablename__ = "stock_reconciliations"

    __table_args__ = (

        ForeignKeyConstraint(
            ["organization_id", "connection_id"],
            [
                "woocommerce_connections.organization_id",
                "woocommerce_connections.id"
            ],
            ondelete="CASCADE",
            name="fk_reconciliation_connection_org"
        ),

        CheckConstraint(
            "status IN ('matched', 'mismatch', 'repaired', 'failed')",
            name="ck_reconciliation_status"
        ),

        Index(
            "ix_reconciliation_connection_created",
            "connection_id",
            "created_at"
        )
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

    internal_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False
    )

    external_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False
    )

    difference: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    attempt_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0"
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    repaired_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
