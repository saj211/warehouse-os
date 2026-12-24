from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.repositories.woocommerce_repository import (
    get_woocommerce_connection
)

from backend.app.integrations.woocommerce_client import (
    WooCommerceClient
)

from backend.app.core.encryption import (
    decrypt_secret
)


class WooCommerceConnectionNotFound(Exception):
    pass


async def synchronize_products(
    db: Session,
    organization_id: UUID,
    connection_id: UUID
):

    connection = get_woocommerce_connection(
        db,
        organization_id,
        connection_id
    )

    if connection is None:
        raise WooCommerceConnectionNotFound(
            "WooCommerce connection not found."
        )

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

    synchronized_products = []

    page = 1

    try:

        while True:

            products = await client.get_products(
                page=page,
                per_page=100
            )

            if not products:
                break

            synchronized_products.extend(products)

            if len(products) < 100:
                break

            page += 1

        return synchronized_products

    finally:

        await client.close()