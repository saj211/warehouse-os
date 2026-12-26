from uuid import UUID
from decimal import Decimal

from sqlalchemy.orm import Session

from backend.app.repositories.stock_sync_repository import (
    get_outbox_event_for_update,
    get_connection_for_sync,
    get_external_product_mapping,
    get_inventory,
    mark_outbox_processing,
    mark_outbox_synced,
)

from backend.app.integrations.woocommerce_client import (
    WooCommerceClient
)

from backend.app.core.encryption import decrypt_secret


class StockSyncEventNotFound(Exception):
    pass


class StockSyncConfigurationError(Exception):
    pass


class StockSyncQuantityError(Exception):
    pass


async def synchronize_stock_event(
    db: Session,
    outbox_event_id: UUID
):

    event = get_outbox_event_for_update(
        db=db,
        event_id=outbox_event_id
    )

    if event is None:
        raise StockSyncEventNotFound(
            "Stock synchronization event not found."
        )

    if event.status == "synced":
        return {
            "status": "already_synced",
            "event_id": str(event.id)
        }

    if event.status == "processing":
        return {
            "status": "already_processing",
            "event_id": str(event.id)
        }

    if event.status == "failed":
        raise StockSyncConfigurationError(
            "Event must be reset to pending before retrying."
        )

    connection = get_connection_for_sync(
        db=db,
        organization_id=event.organization_id,
        connection_id=event.connection_id
    )

    if connection is None:
        raise StockSyncConfigurationError(
            "Active WooCommerce connection not found."
        )

    mapping = get_external_product_mapping(
        db=db,
        organization_id=event.organization_id,
        connection_id=event.connection_id,
        product_id=event.product_id
    )

    if mapping is None:
        raise StockSyncConfigurationError(
            "External product mapping not found."
        )

    inventory = get_inventory(
        db=db,
        organization_id=event.organization_id,
        warehouse_id=event.warehouse_id,
        product_id=event.product_id
    )

    if inventory is None:
        raise StockSyncConfigurationError(
            "Inventory record not found."
        )

    quantity = Decimal(str(inventory.quantity))

    if quantity < 0:
        raise StockSyncQuantityError(
            "Inventory cannot be negative."
        )

    if quantity != quantity.to_integral_value():
        raise StockSyncQuantityError(
            "WooCommerce requires an integer stock quantity."
        )

    consumer_key = decrypt_secret(
        connection.consumer_key_encrypted
    )

    consumer_secret = decrypt_secret(
        connection.consumer_secret_encrypted
    )

    mark_outbox_processing(event)

    db.flush()

    client = WooCommerceClient(
        store_url=connection.store_url,
        consumer_key=consumer_key,
        consumer_secret=consumer_secret
    )

    try:

        await client.update_product_stock(
            external_product_id=mapping.external_product_id,
            quantity=int(quantity)
        )

        mark_outbox_synced(event)

        db.commit()

        return {
            "status": "synced",
            "event_id": str(event.id),
            "product_id": str(event.product_id),
            "quantity": int(quantity)
        }

    except Exception:
        db.rollback()
        raise

    finally:
        await client.close()
