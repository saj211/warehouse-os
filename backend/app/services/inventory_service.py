
import logging
import uuid

from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert as pg_insert

from backend.app.models.product import Product
from backend.app.models.warehouse import Warehouse
from backend.app.models.inventory import Inventory
from backend.app.models.stock_movement import StockMovement
from backend.app.models.external_product_mapping import ExternalProductMapping
from backend.app.models.stock_sync_outbox import StockSyncOutbox
from backend.app.models.woocommerce_connection import WooCommerceConnection

from backend.app.schemas.inventory import (
    StockOperationRequest,
    StockTransferRequest,
)


logger = logging.getLogger(__name__)


class InventoryResourceNotFound(Exception):
    pass


class InsufficientStock(Exception):
    pass


class InvalidTransfer(Exception):
    pass


# --------------------------------------------------
# VALIDATION
# --------------------------------------------------

def validate_product(
    db: Session,
    organization_id: UUID,
    product_id: UUID,
) -> None:

    statement = select(Product.id).where(
        Product.id == product_id,
        Product.organization_id == organization_id,
        Product.is_active.is_(True),
    )

    if db.scalar(statement) is None:
        raise InventoryResourceNotFound(
            "Product not found in this organization."
        )


def validate_warehouse(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
) -> None:

    statement = select(Warehouse.id).where(
        Warehouse.id == warehouse_id,
        Warehouse.organization_id == organization_id,
        Warehouse.is_active.is_(True),
    )

    if db.scalar(statement) is None:
        raise InventoryResourceNotFound(
            "Warehouse not found in this organization."
        )


# --------------------------------------------------
# INVENTORY CREATION AND LOCKING
# --------------------------------------------------

def get_or_create_locked_inventory(
    db: Session,
    organization_id: UUID,
    product_id: UUID,
    warehouse_id: UUID,
) -> Inventory:

    insert_statement = pg_insert(Inventory).values(
        organization_id=organization_id,
        product_id=product_id,
        warehouse_id=warehouse_id,
        quantity=Decimal("0"),
        minimum_stock=Decimal("0"),
    ).on_conflict_do_nothing(
        constraint="uq_inventory_org_warehouse_product"
    )

    db.execute(insert_statement)

    statement = (
        select(Inventory)
        .where(
            Inventory.organization_id == organization_id,
            Inventory.product_id == product_id,
            Inventory.warehouse_id == warehouse_id,
        )
        .with_for_update()
    )

    inventory = db.scalar(statement)

    if inventory is None:
        raise InventoryResourceNotFound(
            "Inventory record could not be created or retrieved."
        )

    return inventory


# --------------------------------------------------
# STOCK SYNCHRONIZATION OUTBOX
# --------------------------------------------------

def create_stock_sync_outbox_records(
    db: Session,
    organization_id: UUID,
    inventory: Inventory,
    stock_movement: StockMovement | None = None,
) -> list[StockSyncOutbox]:
    """
    Create outbox records for all active WooCommerce
    connections mapped to this product and warehouse.

    The records are committed together with the inventory
    transaction. A separate Celery dispatcher processes them.
    """

    mappings = db.scalars(
        select(ExternalProductMapping).where(
            ExternalProductMapping.organization_id == organization_id,
            ExternalProductMapping.product_id == inventory.product_id,
        )
    ).all()

    created_records: list[StockSyncOutbox] = []

    for mapping in mappings:

        connection = db.scalar(
            select(WooCommerceConnection).where(
                WooCommerceConnection.id == mapping.connection_id,
                WooCommerceConnection.organization_id == organization_id,
                WooCommerceConnection.is_active.is_(True),
                WooCommerceConnection.default_warehouse_id
                == inventory.warehouse_id,
            )
        )
        if connection is None:
            continue

        outbox = StockSyncOutbox(
            organization_id=organization_id,
            connection_id=connection.id,
            product_id=inventory.product_id,
            warehouse_id=inventory.warehouse_id,
            stock_movement_id=(
                stock_movement.id
                if stock_movement is not None
                else None
            ),
            quantity=inventory.quantity,
            status="pending",
            attempt_count=0,
        )

        db.add(outbox)
        created_records.append(outbox)

    return created_records


# --------------------------------------------------
# RECEIVE STOCK
# --------------------------------------------------

def receive_stock(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
    operation_data: StockOperationRequest,
) -> StockMovement:

    try:

        validate_product(
            db,
            organization_id,
            operation_data.product_id,
        )

        validate_warehouse(
            db,
            organization_id,
            warehouse_id,
        )

        inventory = get_or_create_locked_inventory(
            db,
            organization_id,
            operation_data.product_id,
            warehouse_id,
        )

        before = inventory.quantity
        change = operation_data.quantity
        after = before + change

        inventory.quantity = after

        movement = StockMovement(
            organization_id=organization_id,
            inventory_id=inventory.id,
            movement_type="receipt",
            quantity_before=before,
            quantity_change=change,
            quantity_after=after,
            reference_type=operation_data.reference_type,
            reference_id=operation_data.reference_id,
            notes=operation_data.notes,
        )

        db.add(movement)

        # Generate the movement ID before referencing it
        # from the outbox record.
        db.flush()

        create_stock_sync_outbox_records(
            db=db,
            organization_id=organization_id,
            inventory=inventory,
            stock_movement=movement,
        )

        db.commit()
        db.refresh(movement)

        return movement

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# ISSUE STOCK
# --------------------------------------------------

def issue_stock_in_transaction(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
    operation_data: StockOperationRequest,
) -> StockMovement:
    """
    Performs stock deduction without committing.

    The caller owns the transaction.

    This function is suitable for use inside larger
    transactions, including WooCommerce order processing.
    """

    validate_product(
        db,
        organization_id,
        operation_data.product_id,
    )

    validate_warehouse(
        db,
        organization_id,
        warehouse_id,
    )

    inventory = get_or_create_locked_inventory(
        db,
        organization_id,
        operation_data.product_id,
        warehouse_id,
    )

    before = inventory.quantity
    change = operation_data.quantity

    if before < change:
        raise InsufficientStock(
            f"Available quantity is {before}, "
            f"requested quantity is {change}."
        )

    after = before - change
    inventory.quantity = after

    movement = StockMovement(
        organization_id=organization_id,
        inventory_id=inventory.id,
        movement_type="sale",
        quantity_before=before,
        quantity_change=-change,
        quantity_after=after,
        reference_type=operation_data.reference_type,
        reference_id=operation_data.reference_id,
        notes=operation_data.notes,
    )

    db.add(movement)
    db.flush()

    create_stock_sync_outbox_records(
        db=db,
        organization_id=organization_id,
        inventory=inventory,
        stock_movement=movement,
    )

    return movement


def return_stock_in_transaction(db, organization_id, inventory, quantity,
                                reference_type, reference_id) -> None:
    """Put goods from a cancelled or refunded order back. The caller commits."""
    locked = get_or_create_locked_inventory(
        db, organization_id, inventory.product_id, inventory.warehouse_id)
    before = locked.quantity
    locked.quantity = before + quantity
    movement = StockMovement(
        organization_id=organization_id, inventory_id=locked.id, movement_type="return",
        quantity_before=before, quantity_change=quantity, quantity_after=locked.quantity,
        reference_type=reference_type, reference_id=reference_id, notes="Order cancelled")
    db.add(movement)
    db.flush()
    create_stock_sync_outbox_records(db, organization_id, locked, movement)


def issue_stock(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
    operation_data: StockOperationRequest,
) -> StockMovement:

    try:

        movement = issue_stock_in_transaction(
            db=db,
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            operation_data=operation_data,
        )

        db.commit()
        db.refresh(movement)

        return movement

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# TRANSFER STOCK
# --------------------------------------------------

def transfer_stock(
    db: Session,
    organization_id: UUID,
    transfer_data: StockTransferRequest,
) -> list[StockMovement]:

    try:

        source_id = transfer_data.source_warehouse_id
        destination_id = transfer_data.destination_warehouse_id

        if source_id == destination_id:
            raise InvalidTransfer(
                "Source and destination warehouses must be different."
            )

        validate_product(
            db,
            organization_id,
            transfer_data.product_id,
        )

        validate_warehouse(db, organization_id, source_id)
        validate_warehouse(db, organization_id, destination_id)

        # Create missing inventory rows in deterministic order.
        warehouse_ids = sorted(
            [source_id, destination_id],
            key=str,
        )

        insert_values = [
            {
                "organization_id": organization_id,
                "product_id": transfer_data.product_id,
                "warehouse_id": warehouse_id,
                "quantity": Decimal("0"),
                "minimum_stock": Decimal("0"),
            }
            for warehouse_id in warehouse_ids
        ]

        insert_statement = pg_insert(Inventory).values(
            insert_values
        ).on_conflict_do_nothing(
            constraint="uq_inventory_org_warehouse_product"
        )

        db.execute(insert_statement)

        # Lock both inventory rows in a consistent order.
        statement = (
            select(Inventory)
            .where(
                Inventory.organization_id == organization_id,
                Inventory.product_id == transfer_data.product_id,
                Inventory.warehouse_id.in_(
                    warehouse_ids
                ),
            )
            .order_by(Inventory.warehouse_id)
            .with_for_update()
        )

        inventories = db.scalars(statement).all()

        if len(inventories) != 2:
            raise InventoryResourceNotFound(
                "Could not retrieve both warehouse inventory records."
            )

        inventory_by_warehouse = {
            inventory.warehouse_id: inventory
            for inventory in inventories
        }

        source_inventory = inventory_by_warehouse[source_id]
        destination_inventory = inventory_by_warehouse[destination_id]

        quantity = transfer_data.quantity

        source_before = source_inventory.quantity
        destination_before = destination_inventory.quantity

        if source_before < quantity:
            raise InsufficientStock(
                f"Source warehouse has {source_before} units; "
                f"{quantity} requested."
            )

        source_after = source_before - quantity
        destination_after = destination_before + quantity

        source_inventory.quantity = source_after
        destination_inventory.quantity = destination_after

        transfer_id = uuid.uuid4()

        outgoing_movement = StockMovement(
            organization_id=organization_id,
            inventory_id=source_inventory.id,
            movement_type="transfer_out",
            quantity_before=source_before,
            quantity_change=-quantity,
            quantity_after=source_after,
            transfer_id=transfer_id,
            reference_type="warehouse_transfer",
            reference_id=str(transfer_id),
            notes=transfer_data.notes,
        )

        incoming_movement = StockMovement(
            organization_id=organization_id,
            inventory_id=destination_inventory.id,
            movement_type="transfer_in",
            quantity_before=destination_before,
            quantity_change=quantity,
            quantity_after=destination_after,
            transfer_id=transfer_id,
            reference_type="warehouse_transfer",
            reference_id=str(transfer_id),
            notes=transfer_data.notes,
        )

        db.add_all([
            outgoing_movement,
            incoming_movement,
        ])

        db.flush()

        # Queue both resulting absolute stock quantities.
        create_stock_sync_outbox_records(
            db=db,
            organization_id=organization_id,
            inventory=source_inventory,
            stock_movement=outgoing_movement,
        )

        create_stock_sync_outbox_records(
            db=db,
            organization_id=organization_id,
            inventory=destination_inventory,
            stock_movement=incoming_movement,
        )

        db.commit()

        db.refresh(outgoing_movement)
        db.refresh(incoming_movement)

        return [
            outgoing_movement,
            incoming_movement,
        ]

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# LIST INVENTORY
# --------------------------------------------------

def get_inventory(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID | None = None,
    product_id: UUID | None = None,
) -> list[Inventory]:

    statement = select(Inventory).where(
        Inventory.organization_id == organization_id
    )

    if warehouse_id is not None:
        statement = statement.where(
            Inventory.warehouse_id == warehouse_id
        )

    if product_id is not None:
        statement = statement.where(
            Inventory.product_id == product_id
        )

    statement = statement.order_by(
        Inventory.updated_at.desc()
    )

    return db.scalars(statement).all()


def get_inventory_by_id(db: Session, organization_id: UUID, inventory_id: UUID) -> Inventory | None:
    return db.scalar(select(Inventory).where(
        Inventory.id == inventory_id,
        Inventory.organization_id == organization_id,
    ))


def get_stock_movements(db: Session, organization_id: UUID, inventory_id: UUID) -> list[StockMovement]:
    return db.scalars(
        select(StockMovement)
        .where(
            StockMovement.organization_id == organization_id,
            StockMovement.inventory_id == inventory_id,
        )
        .order_by(StockMovement.created_at.desc())
    ).all()
