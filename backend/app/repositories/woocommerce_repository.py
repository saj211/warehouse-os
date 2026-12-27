from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.woocommerce_connection import (
    WooCommerceConnection
)

from backend.app.models.external_product_mapping import (
    ExternalProductMapping
)

from backend.app.models.product import Product

from backend.app.models.inventory import Inventory


def get_woocommerce_connection(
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


def get_mapping_by_external_id(
    db: Session,
    connection_id: UUID,
    external_product_id: str
):
    return db.scalar(
        select(ExternalProductMapping).where(
            ExternalProductMapping.connection_id == connection_id,
            ExternalProductMapping.external_product_id == external_product_id
        )
    )


def get_mapping_by_product(
    db: Session,
    connection_id: UUID,
    product_id: UUID
):
    return db.scalar(
        select(ExternalProductMapping).where(
            ExternalProductMapping.connection_id == connection_id,
            ExternalProductMapping.product_id == product_id
        )
    )


def get_product_by_sku(
    db: Session,
    organization_id: UUID,
    sku: str
):
    return db.scalar(
        select(Product).where(
            Product.organization_id == organization_id,
            Product.sku == sku
        )
    )


def get_inventory(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
    product_id: UUID
):
    return db.scalar(
        select(Inventory).where(
            Inventory.organization_id == organization_id,
            Inventory.warehouse_id == warehouse_id,
            Inventory.product_id == product_id
        )
    )

def get_woocommerce_connections(db: Session, organization_id: UUID):
    return db.scalars(
        select(WooCommerceConnection)
        .where(WooCommerceConnection.organization_id == organization_id)
        .order_by(WooCommerceConnection.created_at.desc())
    ).all()


def create_woocommerce_connection(db: Session, connection: WooCommerceConnection):
    db.add(connection)
    db.commit()
    db.refresh(connection)
    return connection
