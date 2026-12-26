from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.woocommerce_connection import (
    WooCommerceConnection
)

from backend.app.models.external_product_mapping import (
    ExternalProductMapping
)

from backend.app.models.inventory import Inventory


def get_connection_for_sync(
    db: Session,
    organization_id: UUID,
    connection_id: UUID
):

    return db.scalar(
        select(WooCommerceConnection).where(
            WooCommerceConnection.id == connection_id,
            WooCommerceConnection.organization_id == organization_id,
            WooCommerceConnection.is_active.is_(True)
        )
    )


def get_external_product_mapping(
    db: Session,
    organization_id: UUID,
    connection_id: UUID,
    product_id: UUID
):

    return db.scalar(
        select(ExternalProductMapping).where(
            ExternalProductMapping.organization_id == organization_id,
            ExternalProductMapping.connection_id == connection_id,
            ExternalProductMapping.product_id == product_id
        )
    )


def get_inventory_quantity(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
    product_id: UUID
):

    return db.scalar(
        select(Inventory.quantity).where(
            Inventory.organization_id == organization_id,
            Inventory.warehouse_id == warehouse_id,
            Inventory.product_id == product_id
        )
    )
