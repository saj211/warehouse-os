import asyncio

from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.repositories.reconciliation_repository import (
    get_active_connections,
    get_connection_products,
    save_reconciliation
)

from backend.app.integrations.woocommerce_client import (
    WooCommerceClient
)

from backend.app.core.encryption import decrypt_secret


def compare_stock_quantities(
    internal_quantity: Decimal,
    external_quantity: Decimal
) -> dict:

    difference = internal_quantity - external_quantity

    status = (
        "matched"
        if difference == Decimal("0")
        else "mismatch"
    )

    return {
        "internal_quantity": internal_quantity,
        "external_quantity": external_quantity,
        "difference": difference,
        "status": status
    }


async def reconcile_connection(
    db: Session,
    connection
):

    consumer_key = decrypt_secret(
        connection.consumer_key_encrypted
    )

    consumer_secret = decrypt_secret(
        connection.consumer_secret_encrypted
    )

    client = WooCommerceClient(
        store_url=connection.store_url,
        consumer_key=consumer_key,
        consumer_secret=consumer_secret
    )

    results = []

    try:
        products = get_connection_products(
            db=db,
            organization_id=connection.organization_id,
            connection_id=connection.id,
            warehouse_id=connection.default_warehouse_id
        )

        for item in products:

            external_product = await client.get_product(
                item.external_product_id
            )

            external_quantity = external_product.get(
                "stock_quantity"
            )

            if external_quantity is None:
                raise ValueError(
                    f"WooCommerce does not provide a managed "
                    f"stock quantity for product "
                    f"{item.external_product_id}."
                )

            internal_quantity = Decimal(
                str(item.internal_quantity)
            )

            external_quantity = Decimal(
                str(external_quantity)
            )

            comparison = compare_stock_quantities(
                internal_quantity=internal_quantity,
                external_quantity=external_quantity
            )

            save_reconciliation(
                db=db,
                organization_id=connection.organization_id,
                connection_id=connection.id,
                product_id=item.product_id,
                internal_quantity=internal_quantity,
                external_quantity=external_quantity,
                difference=comparison["difference"],
                status=comparison["status"]
            )
            db.commit()

            results.append({
                "product_id": str(item.product_id),
                "external_product_id": item.external_product_id,
                **comparison
            })

        db.commit()

        return {
            "connection_id": str(connection.id),
            "status": "completed",
            "products_checked": len(results),
            "results": results
        }

    except Exception:
        db.rollback()
        raise

    finally:
        await client.close()


async def reconcile_all_connections(
    db: Session
):

    connections = get_active_connections(db)

    results = []

    for connection in connections:

        try:
            result = await reconcile_connection(
                db=db,
                connection=connection
            )

            results.append(result)

        except Exception as exc:

            results.append({
                "connection_id": str(connection.id),
                "status": "failed",
                "error": str(exc)
            })

    return {
        "connections_checked": len(connections),
        "results": results
    }
