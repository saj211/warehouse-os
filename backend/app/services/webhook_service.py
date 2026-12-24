from decimal import Decimal, InvalidOperation
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.warehouse import Warehouse
from backend.app.schemas.inventory import StockOperationRequest

from backend.app.repositories.webhook_repository import (
    claim_webhook_event,
    get_product_mapping,
    mark_webhook_processed
)

from backend.app.services.inventory_service import (
    issue_stock_in_transaction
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

    with db.begin():

        # 1. Claim the webhook delivery.
        event_id = claim_webhook_event(
            db,
            organization_id,
            connection_id,
            delivery_id,
            event_type,
            payload
        )

        if event_id is None:
            return {
                "status": "duplicate",
                "processed": False
            }

        # 2. Validate event type.
        if event_type != "order.created":
            raise InvalidWebhookOrder(
                "Unsupported webhook event type."
            )

        # 3. Validate order payload.
        order_id = payload.get("id")
        line_items = payload.get("line_items")

        if not order_id:
            raise InvalidWebhookOrder(
                "WooCommerce order ID is missing."
            )

        if not isinstance(line_items, list) or not line_items:
            raise InvalidWebhookOrder(
                "Order must contain at least one product."
            )

        # 4. Validate warehouse.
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

        # 5. Resolve and aggregate products.
        aggregated_items = {}

        for item in line_items:

            if not isinstance(item, dict):
                raise InvalidWebhookOrder(
                    "Invalid order line item."
                )

            external_product_id = item.get("product_id")
            raw_quantity = item.get("quantity")

            if external_product_id is None or raw_quantity is None:
                raise InvalidWebhookOrder(
                    "Product ID or quantity is missing."
                )

            try:
                quantity = Decimal(str(raw_quantity))

            except (InvalidOperation, ValueError):
                raise InvalidWebhookOrder(
                    "Invalid product quantity."
                )

            if not quantity.is_finite() or quantity <= 0:
                raise InvalidWebhookOrder(
                    "Product quantity must be positive."
                )

            mapping = get_product_mapping(
                db,
                organization_id,
                connection_id,
                str(external_product_id)
            )

            if mapping is None:
                raise InvalidWebhookOrder(
                    f"Unmapped WooCommerce product: "
                    f"{external_product_id}"
                )

            product_id = mapping.product_id

            aggregated_items[product_id] = (
                aggregated_items.get(
                    product_id,
                    Decimal("0")
                ) + quantity
            )

        # 6. Deduct inventory in deterministic order.
        for product_id, quantity in sorted(
            aggregated_items.items(),
            key=lambda item: str(item[0])
        ):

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

        # 7. Mark webhook event as processed.
        mark_webhook_processed(
            db,
            event_id
        )

        # 8. Transaction commits automatically.
        return {
            "status": "processed",
            "processed": True,
            "order_id": order_id
        }
