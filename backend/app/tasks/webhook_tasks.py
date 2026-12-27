from decimal import Decimal, InvalidOperation
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.webhook_event import WebhookEvent
from backend.app.models.woocommerce_connection import WooCommerceConnection
from backend.app.models.warehouse import Warehouse
from backend.app.models.external_order import ExternalOrder
from backend.app.schemas.inventory import StockOperationRequest
from backend.app.repositories.webhook_repository import (
    get_product_mapping,
    mark_webhook_processed,
)
from backend.app.services.inventory_service import issue_stock_in_transaction


class InvalidWebhookOrder(Exception):
    pass


def process_stored_webhook_event(db: Session, event_id: UUID) -> dict:
    """Process a previously committed webhook event.

    Event persistence and inventory processing are intentionally separate
    transactions so a failed order never erases the received webhook record.
    """
    event = db.get(WebhookEvent, event_id)
    if event is None:
        raise InvalidWebhookOrder("Webhook event not found.")
    if event.status == "processed":
        return {"status": "already_processed", "event_id": str(event.id)}

    organization_id = event.organization_id
    connection_id = event.connection_id
    event_type = event.event_type
    payload = event.payload
    db.rollback()  # End the read transaction before opening the write transaction.

    try:
        with db.begin():
            # Lock the durable event to prevent simultaneous duplicate workers.
            locked_event = db.scalar(
                select(WebhookEvent)
                .where(WebhookEvent.id == event_id)
                .with_for_update()
            )
            if locked_event is None:
                raise InvalidWebhookOrder("Webhook event not found.")
            if locked_event.status == "processed":
                return {"status": "already_processed", "event_id": str(event_id)}

            locked_event.status = "processing"
            locked_event.attempt_count += 1
            locked_event.last_error = None

            if event_type != "order.created":
                raise InvalidWebhookOrder(f"Unsupported webhook event type: {event_type}")

            order_id = payload.get("id")
            line_items = payload.get("line_items")
            if order_id is None:
                raise InvalidWebhookOrder("WooCommerce order ID is missing.")
            if not isinstance(line_items, list) or not line_items:
                raise InvalidWebhookOrder("Order must contain at least one product.")

            # Idempotency at the business-order level, in addition to delivery ID.
            existing_order = db.scalar(
                select(ExternalOrder).where(
                    ExternalOrder.connection_id == connection_id,
                    ExternalOrder.external_order_id == str(order_id),
                )
            )
            if existing_order is not None:
                mark_webhook_processed(db, event_id)
                return {"status": "duplicate_order", "processed": False, "order_id": order_id}

            connection = db.scalar(
                select(WooCommerceConnection).where(
                    WooCommerceConnection.id == connection_id,
                    WooCommerceConnection.organization_id == organization_id,
                    WooCommerceConnection.is_active.is_(True),
                )
            )
            if connection is None:
                raise InvalidWebhookOrder("WooCommerce connection is unavailable.")

            warehouse_id = connection.default_warehouse_id
            warehouse = db.scalar(
                select(Warehouse).where(
                    Warehouse.id == warehouse_id,
                    Warehouse.organization_id == organization_id,
                    Warehouse.is_active.is_(True),
                )
            )
            if warehouse is None:
                raise InvalidWebhookOrder("Default warehouse is unavailable.")

            aggregated: dict[UUID, Decimal] = {}
            for item in line_items:
                if not isinstance(item, dict):
                    raise InvalidWebhookOrder("Invalid order line item.")
                external_product_id = item.get("product_id")
                raw_quantity = item.get("quantity")
                if external_product_id is None or raw_quantity is None:
                    raise InvalidWebhookOrder("Product ID or quantity is missing.")
                try:
                    quantity = Decimal(str(raw_quantity))
                except (InvalidOperation, ValueError):
                    raise InvalidWebhookOrder("Invalid product quantity.") from None
                if not quantity.is_finite() or quantity <= 0:
                    raise InvalidWebhookOrder("Product quantity must be positive.")

                mapping = get_product_mapping(
                    db, organization_id, connection_id, str(external_product_id)
                )
                if mapping is None:
                    raise InvalidWebhookOrder(f"Unmapped WooCommerce product: {external_product_id}")
                aggregated[mapping.product_id] = aggregated.get(mapping.product_id, Decimal("0")) + quantity

            for product_id, quantity in sorted(aggregated.items(), key=lambda pair: str(pair[0])):
                operation = StockOperationRequest(
                    product_id=product_id,
                    quantity=quantity,
                    reference_type="woocommerce_order",
                    reference_id=str(order_id),
                    notes=f"WooCommerce order {order_id}",
                )
                issue_stock_in_transaction(db, organization_id, warehouse_id, operation)

            db.add(ExternalOrder(
                organization_id=organization_id,
                connection_id=connection_id,
                external_order_id=str(order_id),
                status="processed",
            ))
            mark_webhook_processed(db, event_id)

        return {"status": "processed", "processed": True, "order_id": order_id}

    except Exception as exc:
        db.rollback()
        # Persist the failure separately; never roll back the received event.
        try:
            with db.begin():
                failed_event = db.scalar(
                    select(WebhookEvent)
                    .where(WebhookEvent.id == event_id)
                    .with_for_update()
                )
                if failed_event is not None and failed_event.status != "processed":
                    failed_event.status = "failed"
                    failed_event.attempt_count += 1
                    failed_event.last_error = str(exc)[:4000]
        except Exception:
            db.rollback()
        raise


from backend.app.core.celery_app import celery_app
from backend.app.core.database import SessionLocal


@celery_app.task(
    bind=True,
    name="warehouse.webhook.process",
    max_retries=5,
)
def process_woocommerce_event_task(self, event_id: str):

    try:
        parsed_event_id = UUID(event_id)
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid webhook event UUID.") from exc

    db = SessionLocal()

    try:
        return process_stored_webhook_event(
            db=db,
            event_id=parsed_event_id,
        )

    except Exception as exc:
        raise self.retry(
            exc=exc,
            countdown=min(
                60 * (2 ** self.request.retries),
                1800,
            ),
        )

    finally:
        db.close()