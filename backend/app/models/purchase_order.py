import uuid

from datetime import datetime

from sqlalchemy import (
    Uuid,
    String,
    Text,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
    CheckConstraint,
    func,
    Index
)
from sqlalchemy.orm import relationship

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class PurchaseOrder(Base):

    __tablename__ = "purchase_orders"

    __table_args__ = (

        UniqueConstraint(
            "organization_id",
            "po_number",
            name="uq_po_organization_number"
        ),

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_po_organization_id"
        ),

        ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name="fk_po_supplier_organization"
        ),

        ForeignKeyConstraint(
            ["organization_id", "warehouse_id"],
            ["warehouses.organization_id", "warehouses.id"],
            name="fk_po_warehouse_organization"
        ),

        CheckConstraint(
            "status IN ('draft', 'ordered', "
            "'partially_received', 'received', 'cancelled')",
            name="ck_po_status_valid"
        ),
        Index(
            "ix_purchase_orders_org_status",
            "organization_id",
            "status"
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

    supplier_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False
    )

    warehouse_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False
    )

    po_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="draft",
        server_default="draft",
        nullable=False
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

    items: Mapped[list["PurchaseOrderItem"]] = relationship(
        "PurchaseOrderItem",
        back_populates="purchase_order",
        cascade="all, delete-orphan"
    )