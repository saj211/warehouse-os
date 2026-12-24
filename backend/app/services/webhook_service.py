from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.webhook_event import WebhookEvent
from backend.app.models.woocommerce_connection import WooCommerceConnection
from backend.app.models.warehouse import Warehouse

from backend.app.schemas.inventory import StockOperationRequest

from backend.app.repositories.webhook_repository import (
    claim_webhook_event,
    get_product_mapping,
    mark_webhook_processed
)

from backend.app.services.inventory_service import (
    issue_stock_in_transaction,
    InsufficientStock,
    InventoryResourceNotFound
)


class InvalidWebhookOrder(Exception):
    pass


def process_woocommerce_order(
    db: Session,
    organization_id: UUID,
    connection_id: UUID,
    warehouse_id: UUID,
    delivery_id: str,
    event_type: str,
    payload: dict
) -> dict:

    try:

        # End the earlier read transaction.
        # The connection was already loaded and authenticated.
        db.rollback()

        # Begin the business transaction.
        event_id = claim_webhook_event(
            db,
            organization_id,
            connection_id,
            delivery_id,
            event_type,
            payload
        )

        if event_id is None:
            db.rollback()

            return {
                "status": "duplicate",
                "processed": False
            }

        if event_type != "order.created":
            raise InvalidWebhookOrder(
                "Unsupported webhook event type."
            )

        order_id = payload.get("id")
        line_items = payload.get("line_items")

        if not order_id or not isinstance(line_items, list) or not line_items:
            raise InvalidWebhookOrder(
                "Invalid WooCommerce order payload."
            )



        # Verify warehouse belongs to the organization.
        warehouse = db.scalar(
            select(Warehouse).where(
                Warehouse.id == warehouse_id,
                Warehouse.organization_id == organization_id,
                Warehouse.is_active.is_(True)
            )
        )

        if warehouse is None:
            raise InvalidWebhookOrder(
                "Default warehouse is unavailable."
            )

        aggregated_items = {}

        for item in line_items:

            external_id = item.get("product_id")
            quantity = item.get("quantity")

            if external_id is None or quantity is None:
                raise InvalidWebhookOrder(
                    "Invalid order line item."
                )

            quantity = Decimal(str(quantity))

            if not quantity.is_finite() or quantity <= 0:
                raise InvalidWebhookOrder(
                    "Invalid product quantity."
                )

            mapping = get_product_mapping(
                db,
                organization_id,
                connection_id,
                str(external_id)
            )

            if mapping is None:
                raise InvalidWebhookOrder(
                    f"Unmapped WooCommerce product: {external_id}"
                )

            product_id = mapping.product_id

            aggregated_items[product_id] = (
                aggregated_items.get(product_id, Decimal("0"))
                + quantity
            )

        # Apply all inventory changes.
        for product_id, quantity in aggregated_items.items():

            operation = StockOperationRequest(
                product_id=product_id,
                quantity=quantity,
                reference_type="woocommerce_order",
                reference_id=str(order_id),
                notes=f"WooCommerce order {order_id}"
            )

            issue_stock_in_transaction(
                db,
                organization_id,
                warehouse_id,
                operation
            )

        # Mark the event as processed.
        mark_webhook_processed(
            db,
            event_id
        )

        # Persist everything together.
        db.commit()

        return {
            "status": "processed",
            "processed": True,
            "order_id": order_id
        }

    except Exception:
        db.rollback()
        raise
