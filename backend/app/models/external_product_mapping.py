import uuid
from datetime import datetime
from sqlalchemy import (
    Uuid,
    String,
    ForeignKeyConstraint,
    UniqueConstraint,
    DateTime,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class ExternalProductMapping(Base):

    __tablename__ = "external_product_mappings"

    __table_args__ = (

        ForeignKeyConstraint(
            ["organization_id", "connection_id"],
            [
                "woocommerce_connections.organization_id",
                "woocommerce_connections.id"
            ],
            ondelete="CASCADE",
            name="fk_external_mapping_connection_org"
        ),

        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            [
                "products.organization_id",
                "products.id"
            ],
            ondelete="RESTRICT",
            name="fk_external_mapping_product_org"
        ),

        UniqueConstraint(
            "connection_id",
            "external_product_id",
            name="uq_external_mapping_store_product"
        ),

        UniqueConstraint(
            "connection_id",
            "product_id",
            name="uq_external_mapping_store_internal_product"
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
        nullable=False
    )

    external_product_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    external_sku: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
