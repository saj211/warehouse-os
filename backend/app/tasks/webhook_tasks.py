from datetime import datetime, timedelta, timezone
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
from backend.app.models.inventory import Inventory
from backend.app.models.stock_movement import StockMovement
from backend.app.services.inventory_service import (
    issue_stock_in_transaction,
    return_stock_in_transaction,
)


class InvalidWebhookOrder(Exception):
    pass


# Order statuses that mean the goods are committed, and those that release them again.
DEDUCT_STATUSES = {"processing", "on-hold", "completed"}
RESTORE_STATUSES = {"cancelled", "refunded", "failed"}


def apply_order(db: Session, organization_id: UUID, connection_id: UUID,
                event_type: str, payload: dict) -> dict:
    """Bring stock in line with an order's status. Safe to run repeatedly."""
    if event_type not in ("order.created", "order.updated"):
        return {"status": "ignored", "reason": f"Unsupported event: {event_type}"}

    order_id = payload.get("id")
    order_status = payload.get("status")
    if order_id is None:
        raise InvalidWebhookOrder("WooCommerce order ID is missing.")

    connection = db.scalar(
        select(WooCommerceConnection).where(
            WooCommerceConnection.id == connection_id,
            WooCommerceConnection.organization_id == organization_id,
            WooCommerceConnection.is_active.is_(True),
        ).with_for_update())  # one order at a time per store: no double deduction
    if connection is None:
        raise InvalidWebhookOrder("WooCommerce connection is unavailable.")

    order = db.scalar(select(ExternalOrder).where(
        ExternalOrder.connection_id == connection_id,
        ExternalOrder.external_order_id == str(order_id)))

    if order_status in RESTORE_STATUSES:
        if order is None or order.status != "processed":
            return {"status": "ignored", "order_id": order_id}
        sales = db.execute(
            select(StockMovement, Inventory)
            .join(Inventory, Inventory.id == StockMovement.inventory_id)
            .where(StockMovement.organization_id == organization_id,
                   StockMovement.reference_type == "woocommerce_order",
                   StockMovement.reference_id == f"{connection_id.hex[:8]}:{order_id}",
                   StockMovement.movement_type == "sale")
            .order_by(Inventory.product_id)).all()
        for sale, inventory in sales:
            return_stock_in_transaction(db, organization_id, inventory, -sale.quantity_change,
                                        sale.reference_type, sale.reference_id)
        order.status = "reversed"
        return {"status": "restored", "order_id": order_id}

    if order_status not in DEDUCT_STATUSES:
        return {"status": "ignored", "reason": "Order not paid yet.", "order_id": order_id}
    if order is not None and order.status == "processed":
        return {"status": "duplicate_order", "order_id": order_id}

    warehouse = db.scalar(select(Warehouse).where(
        Warehouse.id == connection.default_warehouse_id,
        Warehouse.organization_id == organization_id,
        Warehouse.is_active.is_(True)))
    if warehouse is None:
        raise InvalidWebhookOrder("Default warehouse is unavailable.")

    line_items = payload.get("line_items")
    if not isinstance(line_items, list) or not line_items:
        raise InvalidWebhookOrder("Order must contain at least one product.")

    aggregated: dict[UUID, Decimal] = {}
    unmapped: list[str] = []
    for item in line_items:
        if not isinstance(item, dict):
            raise InvalidWebhookOrder("Invalid order line item.")
        # A variation has its own stock, so it takes priority over the parent product.
        external_id = item.get("variation_id") or item.get("product_id")
        try:
            quantity = Decimal(str(item.get("quantity")))
        except InvalidOperation:
            raise InvalidWebhookOrder("Invalid product quantity.") from None
        if external_id is None or not quantity.is_finite() or quantity <= 0:
            raise InvalidWebhookOrder("Invalid order line item.")
        mapping = get_product_mapping(db, organization_id, connection_id, str(external_id))
        if mapping is None:
            unmapped.append(str(external_id))
            continue
        aggregated[mapping.product_id] = aggregated.get(mapping.product_id, Decimal("0")) + quantity

    if not aggregated:
        return {"status": "ignored", "order_id": order_id, "unmapped": unmapped}

    for product_id, quantity in sorted(aggregated.items(), key=lambda pair: str(pair[0])):
        issue_stock_in_transaction(db, organization_id, warehouse.id, StockOperationRequest(
            product_id=product_id, quantity=quantity,
            reference_type="woocommerce_order",
            reference_id=f"{connection_id.hex[:8]}:{order_id}",
            notes=f"WooCommerce order {order_id}"))

    if order is None:
        db.add(ExternalOrder(organization_id=organization_id, connection_id=connection_id,
                             external_order_id=str(order_id), status="processed"))
    else:
        order.status = "processed"  # re-activated after an earlier cancellation
    return {"status": "processed", "order_id": order_id, "unmapped": unmapped}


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

            result = apply_order(db, organization_id, connection_id, event_type, payload)

            mark_webhook_processed(db, event_id)
            if result.get("unmapped"):
                locked_event.last_error = f"Skipped unmapped products: {result['unmapped']}"

        return result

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

@celery_app.task(name="warehouse.webhook.dispatch_stuck")
def dispatch_stuck_webhooks_task():
    """Re-queue events that were saved while the queue was unavailable."""
    db = SessionLocal()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=2)
        ids = db.scalars(select(WebhookEvent.id).where(
            WebhookEvent.status == "received",
            WebhookEvent.received_at < cutoff).limit(100)).all()
        for event_id in ids:
            process_woocommerce_event_task.delay(str(event_id))
        return len(ids)
    finally:
        db.close()
