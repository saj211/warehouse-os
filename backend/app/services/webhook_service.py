
from decimal import Decimal, InvalidOperation
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from backend.app.models.webhook_event import WebhookEvent
from backend.app.models.woocommerce_connection import (
    WooCommerceConnection,
)
from backend.app.models.warehouse import Warehouse
from backend.app.models.external_order import ExternalOrder

from backend.app.repositories.webhook_repository import (
    get_product_mapping,
)

from backend.app.schemas.inventory import StockOperationRequest

from backend.app.services.inventory_service import (
    issue_stock_in_transaction,
)


class InvalidWebhookOrder(Exception):
    """Raised when a WooCommerce order cannot be processed."""


def process_woocommerce_order(
    db: Session,
    event_id: UUID,
) -> dict:
    """
    Process a previously persisted WooCommerce webhook event.

    Processing is performed in one database transaction:

    1. Lock and retrieve the webhook event.
    2. Validate its connection and organization.
    3. Validate the order payload.
    4. Prevent duplicate order processing.
    5. Resolve external product mappings.
    6. Deduct inventory.
    7. Create stock synchronization outbox records.
    8. Mark the webhook event as processed.

    If any operation fails, the entire transaction rolls back.
    """

    with db.begin():

        # --------------------------------------------------
        # 1. Retrieve and lock the webhook event
        # --------------------------------------------------

        event = db.scalar(
            select(WebhookEvent)
            .where(WebhookEvent.id == event_id)
            .with_for_update()
        )

        if event is None:
            raise InvalidWebhookOrder(
                "Webhook event was not found."
            )

        if event.status == "processed":
            return {
                "status": "already_processed",
                "processed": False,
                "event_id": str(event.id),
            }

        if event.event_type != "order.created":
            raise InvalidWebhookOrder(
                f"Unsupported webhook event: {event.event_type}"
            )

        organization_id = event.organization_id
        connection_id = event.connection_id
        payload = event.payload

        # --------------------------------------------------
        # 2. Validate WooCommerce connection
        # --------------------------------------------------

        connection = db.scalar(
            select(WooCommerceConnection).where(
                WooCommerceConnection.id == connection_id,
                WooCommerceConnection.organization_id == organization_id,
                WooCommerceConnection.is_active.is_(True),
            )
        )

        if connection is None:
            raise InvalidWebhookOrder(
                "WooCommerce connection is unavailable."
            )

        warehouse_id = connection.default_warehouse_id

        # --------------------------------------------------
        # 3. Validate default warehouse
        # --------------------------------------------------

        warehouse = db.scalar(
            select(Warehouse).where(
                Warehouse.id == warehouse_id,
                Warehouse.organization_id == organization_id,
                Warehouse.is_active.is_(True),
            )
        )

        if warehouse is None:
            raise InvalidWebhookOrder(
                "Default warehouse is unavailable."
            )

        # --------------------------------------------------
        # 4. Validate order payload
        # --------------------------------------------------

        if not isinstance(payload, dict):
            raise InvalidWebhookOrder(
                "Invalid WooCommerce order payload."
            )

        order_id = payload.get("id")

        if order_id is None:
            raise InvalidWebhookOrder(
                "WooCommerce order ID is missing."
            )

        external_order_id = str(order_id).strip()

        if not external_order_id or len(external_order_id) > 100:
            raise InvalidWebhookOrder(
                "Invalid WooCommerce order ID."
            )

        line_items = payload.get("line_items")

        if not isinstance(line_items, list) or not line_items:
            raise InvalidWebhookOrder(
                "Order must contain at least one product."
            )

        # --------------------------------------------------
        # 5. Prevent duplicate order processing
        # --------------------------------------------------

        order_statement = (
            pg_insert(ExternalOrder)
            .values(
                organization_id=organization_id,
                connection_id=connection_id,
                external_order_id=external_order_id,
                status="processed",
            )
            .on_conflict_do_nothing(
                constraint="uq_external_order_connection"
            )
            .returning(ExternalOrder.id)
        )

        inserted_order_id = db.execute(
            order_statement
        ).scalar_one_or_none()

        if inserted_order_id is None:

            # The order has already been processed through
            # another webhook delivery.

            event.status = "processed"
            event.processed_at = func.now()
            event.last_error = None

            return {
                "status": "duplicate_order",
                "processed": False,
                "order_id": external_order_id,
                "event_id": str(event.id),
            }

        # --------------------------------------------------
        # 6. Resolve and aggregate order products
        # --------------------------------------------------

        aggregated_items: dict[UUID, Decimal] = {}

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
                db=db,
                organization_id=organization_id,
                connection_id=connection_id,
                external_product_id=str(external_product_id),
            )

            if mapping is None:
                raise InvalidWebhookOrder(
                    f"WooCommerce product {external_product_id} "
                    "has no internal product mapping."
                )

            product_id = mapping.product_id

            aggregated_items[product_id] = (
                aggregated_items.get(
                    product_id,
                    Decimal("0"),
                ) + quantity
            )

        # --------------------------------------------------
        # 7. Deduct inventory
        # --------------------------------------------------

        for product_id, quantity in sorted(
            aggregated_items.items(),
            key=lambda item: str(item[0]),
        ):

            operation = StockOperationRequest(
                product_id=product_id,
                quantity=quantity,
                reference_type="woocommerce_order",
                reference_id=external_order_id,
                notes=f"WooCommerce order {external_order_id}",
            )

            issue_stock_in_transaction(
                db=db,
                organization_id=organization_id,
                warehouse_id=warehouse_id,
                operation_data=operation,
            )

        # --------------------------------------------------
        # 8. Mark webhook event as processed
        # --------------------------------------------------

        event.status = "processed"
        event.processed_at = func.now()
        event.last_error = None

        # The context manager commits everything together.

        return {
            "status": "processed",
            "processed": True,
            "event_id": str(event.id),
            "order_id": external_order_id,
            "products_processed": len(aggregated_items),
        }
