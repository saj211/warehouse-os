import uuid

from datetime import datetime

from sqlalchemy import (
    Uuid,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func,
    Text
)

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKeyConstraint
from backend.app.models.base import Base


class WooCommerceConnection(Base):

    __tablename__ = "woocommerce_connections"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_woocommerce_connection_org_id"
        ),

        UniqueConstraint(
            "organization_id",
            "store_url",
            name="uq_woocommerce_connection_org_store"
        ),
        ForeignKeyConstraint(
            ["organization_id", "default_warehouse_id"],
            [
                "warehouses.organization_id",
                "warehouses.id"
            ],
            ondelete="RESTRICT",
            name="fk_woocommerce_connection_default_warehouse"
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
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )

    store_url: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    webhook_secret: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    default_warehouse_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False
    )

    consumer_key_encrypted: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    consumer_secret_encrypted: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )