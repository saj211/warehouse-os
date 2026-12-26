from uuid import UUID
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.stock_sync_outbox import StockSyncOutbox
from backend.app.models.woocommerce_connection import WooCommerceConnection
from backend.app.models.external_product_mapping import ExternalProductMapping
from backend.app.models.inventory import Inventory


def get_outbox_event_for_update(
    db: Session,
    event_id: UUID
):
    return db.scalar(
        select(StockSyncOutbox)
        .where(StockSyncOutbox.id == event_id)
        .with_for_update()
    )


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


def mark_outbox_processing(
    event: StockSyncOutbox
):
    event.status = "processing"
    event.attempt_count += 1
    event.last_error = None


def mark_outbox_synced(
    event: StockSyncOutbox
):
    event.status = "synced"
    event.synced_at = datetime.now(timezone.utc)
    event.last_error = None


def mark_outbox_failed(
    event: StockSyncOutbox,
    error: str
):
    event.status = "failed"
    event.last_error = error[:4000]


def mark_outbox_pending(
    event: StockSyncOutbox,
    error: str
):
    event.status = "pending"
    event.last_error = error[:4000]
