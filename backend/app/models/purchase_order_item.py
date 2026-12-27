import uuid

from decimal import Decimal

from sqlalchemy import (
    Uuid,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    UniqueConstraint,
    CheckConstraint,
    Index
)
from sqlalchemy.orm import relationship
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class PurchaseOrderItem(Base):

    __tablename__ = "purchase_order_items"

    __table_args__ = (

        UniqueConstraint(
            "purchase_order_id",
            "product_id",
            name="uq_po_item_product"
        ),

        ForeignKeyConstraint(
            ["organization_id", "purchase_order_id"],
            ["purchase_orders.organization_id",
             "purchase_orders.id"],
            name="fk_po_item_order_organization"
        ),

        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name="fk_po_item_product_organization"
        ),

        CheckConstraint(
            "received_quantity + cancelled_quantity <= quantity",
            name="ck_po_item_fulfillment"
        ),

        CheckConstraint(
            "quantity > 0",
            name="ck_po_item_quantity_positive"
        ),

        CheckConstraint(
            "received_quantity >= 0 AND "
            "received_quantity <= quantity",
            name="ck_po_item_received_quantity"
        ),

        CheckConstraint(
            "unit_cost >= 0",
            name="ck_po_item_unit_cost_nonnegative"
        ),

        CheckConstraint(
            "cancelled_quantity >= 0",
            name="ck_po_item_cancelled_quantity"
        ),

    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=__import__(
            "sqlalchemy"
        ).func.gen_random_uuid()
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )

    purchase_order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        nullable=False
    )

    received_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        default=Decimal("0"),
        server_default="0",
        nullable=False
    )

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    purchase_order: Mapped["PurchaseOrder"] = relationship(
        "PurchaseOrder",
        back_populates="items"
    )  

    cancelled_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 3),
        default=Decimal("0"),
        server_default="0",
        nullable=False
    )