import uuid

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Uuid,
    ForeignKey,
    Numeric,
    String,
    Text,
    DateTime,
    CheckConstraint,
    func,
    Index
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class StockMovement(Base):

    __tablename__ = "stock_movements"

    __table_args__ = (

        CheckConstraint(
            "quantity_before >= 0",
            name="ck_movement_quantity_before_nonnegative"
        ),

        CheckConstraint(
            "quantity_after >= 0",
            name="ck_movement_quantity_after_nonnegative"
        ),

        CheckConstraint(
            "quantity_change <> 0",
            name="ck_movement_quantity_change_nonzero"
        ),

        CheckConstraint(
            "quantity_after = quantity_before + quantity_change",
            name="ck_movement_quantity_consistency"
        ),

        CheckConstraint(
            "movement_type IN "
            "('receipt', 'sale', 'issue', 'return', "
            "'adjustment', 'transfer_in', 'transfer_out')",
            name="ck_movement_type_valid"
        ),
        Index(
            "ix_stock_movement_org_created",
            "organization_id",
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
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )

    inventory_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("inventories.id", ondelete="RESTRICT"),
        nullable=False
    )

    movement_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    quantity_before: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False
    )

    quantity_change: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False
    )

    quantity_after: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False
    )

    reference_type: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    reference_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    transfer_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
