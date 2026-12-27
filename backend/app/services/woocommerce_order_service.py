from decimal import Decimal

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.webhook_event import WebhookEvent

from backend.app.models.external_product_mapping import (
    ExternalProductMapping
)

from backend.app.models.inventory import Inventory

from backend.app.models.stock_movement import StockMovement


class WooCommerceOrderError(Exception):
    pass


def process_woocommerce_order(
    db: Session,
    event_id: UUID,
    order_data: dict
):

    event = db.scalar(
        select(WebhookEvent)
        .where(WebhookEvent.id == event_id)
        .with_for_update()
    )

    if event is None:
        raise WooCommerceOrderError(
            "Webhook event not found."
        )

    if event.status == "processed":
        return {
            "status": "already_processed"
        }

    if event.status == "processing":
        return {
            "status": "already_processing"
        }

    event.status = "processing"
    db.flush()

    try:

        order_status = order_data.get("status")

        if order_status not in (
            "processing",
            "completed"
        ):
            event.status = "processed"
            event.processed_at = __import__(
                "datetime"
            ).datetime.now(
                __import__("datetime").timezone.utc
            )

            db.commit()

            return {
                "status": "ignored",
                "reason": "Order is not paid or fulfilled."
            }

        connection_id = event.connection_id
        organization_id = event.organization_id

        warehouse_id = None

        from backend.app.models.woocommerce_connection import (
            WooCommerceConnection
        )

        connection = db.scalar(
            select(WooCommerceConnection).where(
                WooCommerceConnection.id == connection_id
            )
        )

        if connection is None:
            raise WooCommerceOrderError(
                "WooCommerce connection not found."
            )

        warehouse_id = connection.default_warehouse_id

        line_items = order_data.get(
            "line_items",
            []
        )

        if not line_items:
            raise WooCommerceOrderError(
                "Order contains no line items."
            )

        for item in line_items:

            external_product_id = str(
                item.get("product_id")
            )

            quantity = Decimal(
                str(item.get("quantity", 0))
            )

            if quantity <= 0:
                raise WooCommerceOrderError(
                    "Invalid order item quantity."
                )

            # Find the internal product using its mapping.
            mapping = db.scalar(
                select(ExternalProductMapping).where(
                    ExternalProductMapping.connection_id == connection_id,
                    ExternalProductMapping.external_product_id == external_product_id
                )
            )

            if mapping is None:
                raise WooCommerceOrderError(
                    f"Product mapping not found: {external_product_id}"
                )

            # Lock inventory to prevent simultaneous deductions.
            inventory = db.scalar(
                select(Inventory)
                .where(
                    Inventory.organization_id == organization_id,
                    Inventory.warehouse_id == warehouse_id,
                    Inventory.product_id == mapping.product_id
                )
                .with_for_update()
            )

            if inventory is None:
                raise WooCommerceOrderError(
                    "Inventory record not found."
                )

            quantity_before = Decimal(
                str(inventory.quantity)
            )

            if quantity_before < quantity:
                raise WooCommerceOrderError(
                    f"Insufficient stock for product {external_product_id}."
                )

            quantity_change = -quantity

            quantity_after = (
                quantity_before + quantity_change
            )

            inventory.quantity = quantity_after

            movement = StockMovement(
                organization_id=organization_id,
                inventory_id=inventory.id,
                movement_type="sale",
                quantity_before=quantity_before,
                quantity_change=quantity_change,
                quantity_after=quantity_after,
                reference_type="woocommerce_order",
                reference_id=str(order_data["id"]),
                notes=f"WooCommerce order #{order_data['id']}"
            )

            db.add(movement)

        event.status = "processed"

        from datetime import datetime, timezone

        event.processed_at = datetime.now(timezone.utc)

        db.commit()

        return {
            "status": "processed",
            "order_id": order_data["id"],
            "items_processed": len(line_items)
        }

    except Exception:
        db.rollback()

        # Record failure separately so the event can be retried.
        event = db.get(WebhookEvent, event_id)

        if event is not None:
            event.status = "failed"
            db.commit()

        raise