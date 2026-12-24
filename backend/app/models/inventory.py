
import uuid

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Uuid,
    ForeignKey,
    Numeric,
    DateTime,
    UniqueConstraint,
    CheckConstraint,
    func, 
    Index
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class Inventory(Base):

    __tablename__ = "inventories"

    __table_args__ = (

        UniqueConstraint(
            "organization_id",
            "warehouse_id",
            "product_id",
            name="uq_inventory_org_warehouse_product"
        ),

        CheckConstraint(
            "quantity >= 0",
            name="ck_inventory_quantity_nonnegative"
        ),

        CheckConstraint(
            "minimum_stock >= 0",
            name="ck_inventory_minimum_stock_nonnegative"
        ),
        Index(
            "ix_inventory_org_warehouse",
            "organization_id",
            "warehouse_id"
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

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False,
        default=Decimal("0"),
        server_default="0"
    )

    minimum_stock: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False,
        default=Decimal("0"),
        server_default="0"
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
