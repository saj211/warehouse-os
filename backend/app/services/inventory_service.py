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

from backend.app.schemas.inventory import (
    StockOperationRequest,
    StockTransferRequest
)


class InventoryResourceNotFound(Exception):
    pass


class InsufficientStock(Exception):
    pass


class InvalidTransfer(Exception):
    pass


# -----------------------------------------
# VALIDATION
# -----------------------------------------

def validate_product(
    db: Session,
    organization_id: UUID,
    product_id: UUID
) -> None:

    statement = select(Product.id).where(
        Product.id == product_id,
        Product.organization_id == organization_id,
        Product.is_active.is_(True)
    )

    if db.scalar(statement) is None:
        raise InventoryResourceNotFound(
            "Product not found in this organization."
        )


def validate_warehouse(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID
) -> None:

    statement = select(Warehouse.id).where(
        Warehouse.id == warehouse_id,
        Warehouse.organization_id == organization_id,
        Warehouse.is_active.is_(True)
    )

    if db.scalar(statement) is None:
        raise InventoryResourceNotFound(
            "Warehouse not found in this organization."
        )


# -----------------------------------------
# CREATE OR LOCK INVENTORY FOR MULTIPLE CONCURRENT REQUESTS
# -----------------------------------------

def get_or_create_locked_inventory(
    db: Session,
    organization_id: UUID,
    product_id: UUID,
    warehouse_id: UUID
) -> Inventory:

    insert_statement = pg_insert(Inventory).values(
        organization_id=organization_id,
        product_id=product_id,
        warehouse_id=warehouse_id,
        quantity=Decimal("0"),
        minimum_stock=Decimal("0")
    ).on_conflict_do_nothing(
        constraint="uq_inventory_org_warehouse_product"
    )

    db.execute(insert_statement)

    statement = select(Inventory).where(
        Inventory.organization_id == organization_id,
        Inventory.product_id == product_id,
        Inventory.warehouse_id == warehouse_id
    ).with_for_update()

    inventory = db.scalar(statement)

    if inventory is None:
        raise InventoryResourceNotFound(
            "Inventory record could not be created or retrieved."
        )

    return inventory


# -----------------------------------------
# RECEIVE STOCK
# -----------------------------------------

def receive_stock(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
    operation_data: StockOperationRequest
) -> StockMovement:

    try:

        validate_product(
            db,
            organization_id,
            operation_data.product_id
        )

        validate_warehouse(
            db,
            organization_id,
            warehouse_id
        )

        inventory = get_or_create_locked_inventory(
            db,
            organization_id,
            operation_data.product_id,
            warehouse_id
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
            notes=operation_data.notes
        )

        db.add(movement)

        db.commit()
        db.refresh(movement)

        return movement

    except Exception:
        db.rollback()
        raise


# -----------------------------------------
# ISSUE STOCK
# -----------------------------------------


def issue_stock_in_transaction(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
    operation_data: StockOperationRequest
) -> StockMovement:

    validate_product(
        db,
        organization_id,
        operation_data.product_id
    )

    validate_warehouse(
        db,
        organization_id,
        warehouse_id
    )

    inventory = get_or_create_locked_inventory(
        db,
        organization_id,
        operation_data.product_id,
        warehouse_id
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
        notes=operation_data.notes
    )

    db.add(movement)

    return movement


def issue_stock(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
    operation_data: StockOperationRequest
) -> StockMovement:

    try:
        movement = issue_stock_in_transaction(
            db,
            organization_id,
            warehouse_id,
            operation_data
        )

        db.commit()
        db.refresh(movement)

        return movement

    except Exception:
        db.rollback()
        raise

# -----------------------------------------
# TRANSFER STOCK
# -----------------------------------------

def transfer_stock(
    db: Session,
    organization_id: UUID,
    transfer_data: StockTransferRequest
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
            transfer_data.product_id
        )

        validate_warehouse(db, organization_id, source_id)
        validate_warehouse(db, organization_id, destination_id)

        # Insert missing inventory records in deterministic order.
        warehouse_ids = sorted(
            [source_id, destination_id],
            key=str
        )

        insert_values = [
            {
                "organization_id": organization_id,
                "product_id": transfer_data.product_id,
                "warehouse_id": warehouse_id,
                "quantity": Decimal("0"),
                "minimum_stock": Decimal("0")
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
                    [source_id, destination_id]
                )
            )
            .order_by(Inventory.id)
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

        # Update both inventory records.
        source_inventory.quantity = source_after
        destination_inventory.quantity = destination_after

        transfer_id = uuid.uuid4()

        # Create both historical records.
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
            notes=transfer_data.notes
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
            notes=transfer_data.notes
        )

        db.add_all([
            outgoing_movement,
            incoming_movement
        ])

        db.commit()

        db.refresh(outgoing_movement)
        db.refresh(incoming_movement)

        return [
            outgoing_movement,
            incoming_movement
        ]

    except Exception:
        db.rollback()
        raise


# -----------------------------------------
# LIST INVENTORY
# -----------------------------------------

def get_inventory(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID | None = None,
    product_id: UUID | None = None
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

    statement = statement.order_by(Inventory.updated_at.desc())

    return db.scalars(statement).all()


def get_inventory_by_id(
    db: Session,
    organization_id: UUID,
    inventory_id: UUID
) -> Inventory | None:

    statement = select(Inventory).where(
        Inventory.id == inventory_id,
        Inventory.organization_id == organization_id
    )

    return db.scalar(statement)


# -----------------------------------------
# MOVEMENT HISTORY
# -----------------------------------------

def get_stock_movements(
    db: Session,
    organization_id: UUID,
    inventory_id: UUID
) -> list[StockMovement]:

    statement = (
        select(StockMovement)
        .where(
            StockMovement.organization_id == organization_id,
            StockMovement.inventory_id == inventory_id
        )
        .order_by(StockMovement.created_at.desc())
    )

    return db.scalars(statement).all()


