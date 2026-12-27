from uuid import UUID
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.woocommerce_connection import WooCommerceConnection
from backend.app.models.external_product_mapping import ExternalProductMapping
from backend.app.models.inventory import Inventory
from backend.app.models.stock_reconciliation import StockReconciliation


def get_active_connections(db: Session):
    return list(
        db.scalars(
            select(WooCommerceConnection).where(
                WooCommerceConnection.is_active.is_(True)
            )
        ).all()
    )


def get_connection_products(
    db: Session,
    organization_id: UUID,
    connection_id: UUID,
    warehouse_id: UUID
):
    statement = (
        select(
            ExternalProductMapping.product_id,
            ExternalProductMapping.external_product_id,
            Inventory.quantity.label("internal_quantity")
        )
        .join(
            Inventory,
            (
                Inventory.organization_id
                == ExternalProductMapping.organization_id
            )
            & (
                Inventory.product_id
                == ExternalProductMapping.product_id
            )
        )
        .where(
            ExternalProductMapping.organization_id == organization_id,
            ExternalProductMapping.connection_id == connection_id,
            Inventory.warehouse_id == warehouse_id
        )
    )

    return list(db.execute(statement).all())


def save_reconciliation(
    db: Session,
    organization_id: UUID,
    connection_id: UUID,
    product_id: UUID,
    internal_quantity: Decimal,
    external_quantity: Decimal,
    difference: Decimal,
    status: str
):

    reconciliation = StockReconciliation(
        organization_id=organization_id,
        connection_id=connection_id,
        product_id=product_id,
        internal_quantity=internal_quantity,
        external_quantity=external_quantity,
        difference=difference,
        status=status
    )

    db.add(reconciliation)

    return reconciliation
