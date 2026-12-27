
import asyncio
import logging

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select, func

from backend.app.core.celery_app import celery_app
from backend.app.core.database import SessionLocal
from backend.app.core.encryption import decrypt_secret

from backend.app.models.stock_sync_outbox import StockSyncOutbox
from backend.app.models.woocommerce_connection import WooCommerceConnection
from backend.app.models.external_product_mapping import ExternalProductMapping
from backend.app.models.inventory import Inventory

from backend.app.integrations.woocommerce_client import WooCommerceClient


logger = logging.getLogger(__name__)


@celery_app.task(
    name="warehouse.stock.dispatch_pending",
)
def dispatch_pending_stock_sync_task(batch_size: int = 100):
    db = SessionLocal()

    try:
        pending_ids = db.scalars(
            select(StockSyncOutbox.id)
            .where(StockSyncOutbox.status == "pending")
            .order_by(StockSyncOutbox.created_at.asc())
            .limit(batch_size)
        ).all()

        dispatched = 0

        for outbox_id in pending_ids:
            try:
                synchronize_stock_task.delay(str(outbox_id))
                dispatched += 1

            except Exception:
                logger.exception(
                    "Could not dispatch outbox record %s",
                    outbox_id,
                )

        return {
            "found": len(pending_ids),
            "dispatched": dispatched,
        }

    finally:
        db.close()


@celery_app.task(
    bind=True,
    name="warehouse.stock.sync",
    max_retries=5,
)
def synchronize_stock_task(self, outbox_id: str):

    try:
        parsed_id = UUID(outbox_id)

    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid outbox UUID.") from exc

    return asyncio.run(
        synchronize_stock_async(
            task=self,
            outbox_id=parsed_id,
        )
    )


async def synchronize_stock_async(task, outbox_id: UUID):

    db = SessionLocal()
    client = None

    try:
        with db.begin():

            # 1. Lock the outbox record.
            outbox = db.scalar(
                select(StockSyncOutbox)
                .where(StockSyncOutbox.id == outbox_id)
                .with_for_update(skip_locked=True)
            )

            if outbox is None:
                return {"status": "not_found_or_locked"}

            if outbox.status == "synced":
                return {"status": "already_synced"}

            if outbox.status == "failed":
                return {"status": "permanently_failed"}

            if outbox.status != "pending":
                return {
                    "status": "unsupported_status",
                    "current_status": outbox.status,
                }

            outbox.status = "processing"
            outbox.attempt_count += 1

            # 2. Serialize updates for the same external product.
            lock_key = (
                f"{outbox.connection_id}:{outbox.product_id}"
            )

            db.execute(
                select(
                    func.pg_advisory_xact_lock(
                        func.hashtextextended(lock_key, 0)
                    )
                )
            )

            # 3. Retrieve the connection.
            connection = db.scalar(
                select(WooCommerceConnection).where(
                    WooCommerceConnection.id == outbox.connection_id,
                    WooCommerceConnection.organization_id
                    == outbox.organization_id,
                    WooCommerceConnection.is_active.is_(True),
                )
            )

            if connection is None:
                raise ValueError(
                    "WooCommerce connection is unavailable."
                )

            if connection.default_warehouse_id != outbox.warehouse_id:
                raise ValueError(
                    "Outbox warehouse does not match connection warehouse."
                )

            # 4. Retrieve product mapping.
            mapping = db.scalar(
                select(ExternalProductMapping).where(
                    ExternalProductMapping.organization_id
                    == outbox.organization_id,
                    ExternalProductMapping.connection_id
                    == outbox.connection_id,
                    ExternalProductMapping.product_id
                    == outbox.product_id,
                )
            )

            if mapping is None:
                raise ValueError(
                    "External product mapping not found."
                )

            # 5. Retrieve the LATEST internal quantity.
            inventory = db.scalar(
                select(Inventory)
                .where(
                    Inventory.organization_id
                    == outbox.organization_id,
                    Inventory.product_id == outbox.product_id,
                    Inventory.warehouse_id == outbox.warehouse_id,
                )
                .with_for_update()
            )

            if inventory is None:
                raise ValueError(
                    "Inventory record not found."
                )

            quantity = Decimal(str(inventory.quantity))

            if not quantity.is_finite() or quantity < 0:
                raise ValueError("Invalid inventory quantity.")

            if quantity != quantity.to_integral_value():
                raise ValueError(
                    "WooCommerce stock quantity must be an integer. "
                    "Fractional inventory cannot be truncated."
                )

            stock_quantity = int(quantity)

            # 6. Validate credentials.
            if not connection.consumer_key_encrypted:
                raise ValueError("WooCommerce consumer key is missing.")

            if not connection.consumer_secret_encrypted:
                raise ValueError("WooCommerce consumer secret is missing.")

            client = WooCommerceClient(
                store_url=connection.store_url,
                consumer_key=decrypt_secret(
                    connection.consumer_key_encrypted
                ),
                consumer_secret=decrypt_secret(
                    connection.consumer_secret_encrypted
                ),
            )

            # 7. Update WooCommerce.
            response = await client.client.put(
                f"{client.base_url}/products/{mapping.external_product_id}",
                json={
                    "manage_stock": True,
                    "stock_quantity": stock_quantity,
                },
            )

            response.raise_for_status()
            response_data = response.json()

            # 8. Mark outbox as synchronized.
            outbox.status = "synced"
            outbox.synced_at = datetime.now(timezone.utc)
            outbox.last_error = None

        logger.info(
            "Stock synchronized: outbox=%s product=%s quantity=%s",
            outbox_id,
            mapping.external_product_id,
            stock_quantity,
        )

        return {
            "status": "synced",
            "outbox_id": str(outbox_id),
            "product_id": str(outbox.product_id),
            "external_product_id": mapping.external_product_id,
            "quantity": stock_quantity,
            "woocommerce_product_id": response_data.get("id"),
        }

    except Exception as exc:

        db.rollback()

        logger.exception(
            "Stock synchronization failed: %s",
            outbox_id,
        )

        try:
            with db.begin():

                outbox = db.scalar(
                    select(StockSyncOutbox)
                    .where(StockSyncOutbox.id == outbox_id)
                    .with_for_update()
                )

                if outbox is not None:
                    outbox.last_error = str(exc)[:2000]

                    if task.request.retries >= task.max_retries:
                        outbox.status = "failed"
                    else:
                        outbox.status = "pending"

        except Exception:
            db.rollback()
            logger.exception(
                "Could not update outbox failure status: %s",
                outbox_id,
            )

        if task.request.retries >= task.max_retries:
            raise

        raise task.retry(
            exc=exc,
            countdown=min(
                60 * (2 ** task.request.retries),
                1800,
            ),
        )

    finally:
        if client is not None:
            await client.close()

        db.close()
