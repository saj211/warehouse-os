from uuid import UUID
import secrets
from sqlalchemy.orm import Session

import re
import ipaddress
import socket
from urllib.parse import urlparse
from backend.app.core.config import settings

from decimal import Decimal, InvalidOperation
from html import unescape
from uuid import UUID

from sqlalchemy import select

from backend.app.models.category import Category
from backend.app.models.product import Product
from backend.app.models.inventory import Inventory
from backend.app.models.stock_movement import StockMovement

from backend.app.models.external_product_mapping import (
    ExternalProductMapping
)

from backend.app.repositories.woocommerce_repository import (
    get_woocommerce_connection,
    get_mapping_by_external_id,
    get_mapping_by_product,
    get_product_by_sku,
    get_inventory,
    get_woocommerce_connections,
    create_woocommerce_connection
)

from backend.app.integrations.woocommerce_client import (
    WooCommerceClient
)

from backend.app.core.encryption import decrypt_secret

from backend.app.models.warehouse import Warehouse
from backend.app.models.woocommerce_connection import (
    WooCommerceConnection
)
from backend.app.core.encryption import encrypt_secret


class InvalidWooCommerceCredentials(Exception):
    pass


class InvalidDefaultWarehouse(Exception):
    pass


class WooCommerceConnectionNotFound(Exception):
    pass



def check_store_url(store_url: str) -> None:
    """Outside development, only public HTTPS stores (blocks requests to internal servers)."""
    if settings.environment == "development":
        return
    parsed = urlparse(store_url)
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(parsed.hostname, 443)}
        public = all(ipaddress.ip_address(a).is_global for a in addresses)
    except (OSError, ValueError):
        public = False
    if parsed.scheme != "https" or not public:
        raise InvalidWooCommerceCredentials("Store URL must be a public https:// address.")


def clean_description(value: str | None) -> str | None:
    if not value:
        return None

    text = re.sub(r"<[^>]*>", " ", value)
    text = unescape(text)

    return " ".join(text.split())


def parse_decimal(value, default="0") -> Decimal:
    try:
        result = Decimal(str(value if value is not None else default))

        if not result.is_finite():
            return Decimal(default)

        return result

    except (InvalidOperation, ValueError, TypeError):
        return Decimal(default)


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

    summary = {
        "created": 0,
        "updated": 0,
        "mappings_created": 0,
        "inventory_created": 0,
        "skipped": 0,
        "skipped_products": []
    }

    try:

        # Get or create the default import category.
        category = db.scalar(
            select(Category).where(
                Category.organization_id == organization_id,
                Category.name == "WooCommerce Imports"
            )
        )

        if category is None:
            category = Category(
                organization_id=organization_id,
                name="WooCommerce Imports",
                description="Products imported from WooCommerce."
            )

            db.add(category)
            db.flush()

        page = 1

        while True:

            external_products = await client.get_products(
                page=page,
                per_page=100
            )

            if not external_products:
                break

            for external in external_products:

                external_id = str(external.get("id", ""))

                external_sku = (
                    str(external.get("sku") or "").strip()
                    or None
                )

                # We currently import simple published products only.
                if (
                    external.get("type") != "simple"
                    or external.get("status") != "publish"
                ):
                    summary["skipped"] += 1
                    summary["skipped_products"].append({
                        "external_id": external_id,
                        "reason": "Only published simple products are supported."
                    })
                    continue

                if not external_id:
                    summary["skipped"] += 1
                    continue

                # Generate a stable internal SKU if WooCommerce has none.
                internal_sku = external_sku or (
                    f"WC-{connection.id.hex[:8]}-{external_id}"
                )

                if len(internal_sku) > 100:
                    summary["skipped"] += 1
                    summary["skipped_products"].append({
                        "external_id": external_id,
                        "reason": "SKU exceeds the 100-character limit."
                    })
                    continue

                title = str(
                    external.get("name") or ""
                ).strip()

                if not title:
                    summary["skipped"] += 1
                    continue

                title = title[:200]

                description = clean_description(
                    external.get("description")
                )

                selling_price = parse_decimal(
                    external.get("regular_price")
                    or external.get("price")
                )

                if selling_price < 0:
                    summary["skipped"] += 1
                    continue

                # 1. Find an existing external mapping.
                mapping = get_mapping_by_external_id(
                    db,
                    connection.id,
                    external_id
                )

                product = None

                if mapping is not None:

                    product = db.scalar(
                        select(Product).where(
                            Product.id == mapping.product_id,
                            Product.organization_id == organization_id
                        )
                    )

                    mapping.external_sku = external_sku

                else:

                    # 2. Match an existing internal product by SKU.
                    product = get_product_by_sku(
                        db,
                        organization_id,
                        internal_sku
                    )

                    if product is not None:

                        # A single store cannot map two external products
                        # to the same internal product.
                        existing_mapping = get_mapping_by_product(
                            db,
                            connection.id,
                            product.id
                        )

                        if existing_mapping is not None:
                            summary["skipped"] += 1
                            summary["skipped_products"].append({
                                "external_id": external_id,
                                "reason": "This internal product is already mapped to another product in this store."
                            })
                            continue

                is_new_product = product is None

                # 3. Create a new internal product when necessary.
                if is_new_product:

                    product = Product(
                        organization_id=organization_id,
                        sku=internal_sku,
                        title=title,
                        description=description,
                        category_id=category.id,
                        purchase_price=Decimal("0"),
                        selling_price=selling_price
                    )

                    db.add(product)
                    db.flush()

                    summary["created"] += 1

                else:

                    # Update externally managed catalog fields.
                    product.title = title
                    product.description = description
                    product.selling_price = selling_price

                    summary["updated"] += 1

                # 4. Create the external mapping if it doesn't exist.
                if mapping is None:

                    mapping = ExternalProductMapping(
                        organization_id=organization_id,
                        connection_id=connection.id,
                        product_id=product.id,
                        external_product_id=external_id,
                        external_sku=external_sku
                    )

                    db.add(mapping)
                    db.flush()

                    summary["mappings_created"] += 1

                # 5. Create inventory only if it doesn't exist.
                inventory = get_inventory(
                    db,
                    organization_id,
                    connection.default_warehouse_id,
                    product.id
                )

                if inventory is None:

                    if (
                        external.get("manage_stock")
                        and external.get("stock_quantity") is not None
                    ):
                        initial_quantity = parse_decimal(
                            external.get("stock_quantity")
                        )
                    else:
                        initial_quantity = Decimal("0")

                    # Our internal inventory must never be negative.
                    initial_quantity = max(
                        initial_quantity,
                        Decimal("0")
                    )

                    inventory = Inventory(
                        organization_id=organization_id,
                        warehouse_id=connection.default_warehouse_id,
                        product_id=product.id,
                        quantity=initial_quantity,
                        minimum_stock=Decimal("0")
                    )

                    db.add(inventory)
                    db.flush()

                    summary["inventory_created"] += 1

                    # Record the initial imported stock in the audit history.
                    if initial_quantity > 0:

                        movement = StockMovement(
                            organization_id=organization_id,
                            inventory_id=inventory.id,
                            movement_type="adjustment",
                            quantity_before=Decimal("0"),
                            quantity_change=initial_quantity,
                            quantity_after=initial_quantity,
                            reference_type="woocommerce_import",
                            reference_id=external_id,
                            notes="Initial inventory imported from WooCommerce."
                        )

                        db.add(movement)

            if len(external_products) < 100:
                break

            page += 1

        # Commit all imported records together.
        db.commit()

        return summary

    except Exception:
        db.rollback()
        raise

    finally:
        await client.close()

async def create_connection(
    db: Session,
    organization_id: UUID,
    connection_data
):
    warehouse = db.scalar(
        select(Warehouse).where(
            Warehouse.id == connection_data.default_warehouse_id,
            Warehouse.organization_id == organization_id,
            Warehouse.is_active.is_(True)
        )
    )

    if warehouse is None:
        raise InvalidDefaultWarehouse(
            "The selected warehouse does not exist."
        )

    store_url = str(
        connection_data.store_url
    ).rstrip("/")

    check_store_url(store_url)

    client = WooCommerceClient(
        store_url=store_url,
        consumer_key=connection_data.consumer_key,
        consumer_secret=connection_data.consumer_secret
    )

    try:
        await client.get_products(
            page=1,
            per_page=1
        )

    except Exception as exc:
        raise InvalidWooCommerceCredentials(
            "Could not connect to WooCommerce. "
            "Check your store URL and API credentials."
        ) from exc

    finally:
        await client.close()

    connection = WooCommerceConnection(
        organization_id=organization_id,
        store_url=store_url,
        default_warehouse_id=warehouse.id,
        consumer_key_encrypted=encrypt_secret(
            connection_data.consumer_key
        ),
        consumer_secret_encrypted=encrypt_secret(
            connection_data.consumer_secret
        ),
        webhook_secret=secrets.token_urlsafe(32),
        is_active=True
    )

    return create_woocommerce_connection(
        db,
        connection
    )


def list_connections(
    db: Session,
    organization_id: UUID
):
    return get_woocommerce_connections(
        db,
        organization_id
    )
    