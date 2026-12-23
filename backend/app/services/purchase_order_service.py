
from uuid import UUID
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.repositories import (purchase_order_repository)
from backend.app.models.supplier import Supplier
from backend.app.models.product import Product
from backend.app.models.warehouse import Warehouse
from backend.app.models.purchase_order import PurchaseOrder
from backend.app.models.purchase_order_item import PurchaseOrderItem
from backend.app.models.stock_movement import StockMovement

from backend.app.services.inventory_service import (
    get_or_create_locked_inventory
)

from backend.app.schemas.purchase_order import (
    PurchaseOrderCreate
)


class PurchaseOrderResourceNotFound(Exception):
    pass


class InvalidPurchaseOrderState(Exception):
    pass


class InvalidReceipt(Exception):
    pass


# -----------------------------------------
# CREATE PURCHASE ORDER
# -----------------------------------------

def create_purchase_order(
    db: Session,
    organization_id: UUID,
    order_data: PurchaseOrderCreate
) -> PurchaseOrder:

    try:

        supplier = db.scalar(
            select(Supplier).where(
                Supplier.id == order_data.supplier_id,
                Supplier.organization_id == organization_id,
                Supplier.is_active.is_(True)
            )
        )

        if supplier is None:
            raise PurchaseOrderResourceNotFound(
                "Supplier not found in this organization."
            )

        warehouse = db.scalar(
            select(Warehouse).where(
                Warehouse.id == order_data.warehouse_id,
                Warehouse.organization_id == organization_id,
                Warehouse.is_active.is_(True)
            )
        )

        if warehouse is None:
            raise PurchaseOrderResourceNotFound(
                "Warehouse not found in this organization."
            )

        product_ids = [
            item.product_id
            for item in order_data.items
        ]

        if len(product_ids) != len(set(product_ids)):
            raise InvalidReceipt(
                "A product can only appear once in a purchase order."
            )

        products = db.scalars(
            select(Product).where(
                Product.organization_id == organization_id,
                Product.id.in_(product_ids),
                Product.is_active.is_(True)
            )
        ).all()

        if len(products) != len(set(product_ids)):
            raise PurchaseOrderResourceNotFound(
                "One or more products were not found in this organization."
            )

        order = PurchaseOrder(
            organization_id=organization_id,
            supplier_id=order_data.supplier_id,
            warehouse_id=order_data.warehouse_id,
            po_number=order_data.po_number,
            status="draft",
            notes=order_data.notes
        )

        db.add(order)
        db.flush()

        items = [
            PurchaseOrderItem(
                organization_id=organization_id,
                purchase_order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                received_quantity=Decimal("0"),
                cancelled_quantity=Decimal("0"),
                unit_cost=item.unit_cost
            )
            for item in order_data.items
        ]

        db.add_all(items)

        db.commit()
        db.refresh(order)

        return order

    except Exception:
        db.rollback()
        raise


# -----------------------------------------
# SUBMIT PURCHASE ORDER
# -----------------------------------------

def submit_purchase_order(
    db: Session,
    organization_id: UUID,
    purchase_order_id: UUID
) -> PurchaseOrder:

    try:

        order = db.scalar(
            select(PurchaseOrder)
            .where(
                PurchaseOrder.id == purchase_order_id,
                PurchaseOrder.organization_id == organization_id
            )
            .with_for_update()
        )

        if order is None:
            raise PurchaseOrderResourceNotFound(
                "Purchase order not found."
            )

        if order.status != "draft":
            raise InvalidPurchaseOrderState(
                "Only draft purchase orders can be submitted."
            )

        order.status = "ordered"

        db.commit()
        db.refresh(order)

        return order

    except Exception:
        db.rollback()
        raise


# -----------------------------------------
# RECEIVE PURCHASE ORDER ITEM
# -----------------------------------------

def receive_purchase_order_item(
    db: Session,
    organization_id: UUID,
    purchase_order_id: UUID,
    item_id: UUID,
    received_quantity: Decimal
) -> StockMovement:

    try:

        # Lock parent purchase order first.
        order = db.scalar(
            select(PurchaseOrder)
            .where(
                PurchaseOrder.id == purchase_order_id,
                PurchaseOrder.organization_id == organization_id
            )
            .with_for_update()
        )

        if order is None:
            raise PurchaseOrderResourceNotFound(
                "Purchase order not found."
            )

        if order.status not in (
            "ordered",
            "partially_received"
        ):
            raise InvalidPurchaseOrderState(
                "This purchase order cannot receive stock."
            )

        # Lock the specific child item.
        item = db.scalar(
            select(PurchaseOrderItem)
            .where(
                PurchaseOrderItem.id == item_id,
                PurchaseOrderItem.purchase_order_id == order.id,
                PurchaseOrderItem.organization_id == organization_id
            )
            .with_for_update()
        )

        if item is None:
            raise PurchaseOrderResourceNotFound(
                "Purchase order item not found."
            )

        if received_quantity <= 0:
            raise InvalidReceipt(
                "Received quantity must be positive."
            )

        # Exclude both received and cancelled quantities.
        remaining = (
            item.quantity
            - item.received_quantity
            - item.cancelled_quantity
        )

        if received_quantity > remaining:
            raise InvalidReceipt(
                f"Only {remaining} units remain to be received."
            )

        # Lock the shared inventory record.
        inventory = get_or_create_locked_inventory(
            db,
            organization_id,
            item.product_id,
            order.warehouse_id
        )

        before = inventory.quantity
        after = before + received_quantity

        # Update inventory.
        inventory.quantity = after

        # Update purchase order item.
        item.received_quantity += received_quantity

        # Create permanent stock movement.
        movement = StockMovement(
            organization_id=organization_id,
            inventory_id=inventory.id,
            movement_type="receipt",
            quantity_before=before,
            quantity_change=received_quantity,
            quantity_after=after,
            reference_type="purchase_order",
            reference_id=order.po_number,
            notes=f"Received against {order.po_number}"
        )

        db.add(movement)

        # Flush pending changes before evaluating final state.
        db.flush()

        # Lock and retrieve all order items.
        order_items = db.scalars(
            select(PurchaseOrderItem)
            .where(
                PurchaseOrderItem.purchase_order_id == order.id,
                PurchaseOrderItem.organization_id == organization_id
            )
            .order_by(PurchaseOrderItem.id)
            .with_for_update()
        ).all()

        all_fulfilled = all(
            (
                po_item.received_quantity
                + po_item.cancelled_quantity
            ) >= po_item.quantity
            for po_item in order_items
        )

        order.status = (
            "received"
            if all_fulfilled
            else "partially_received"
        )

        # Commit inventory, item, movement and order together.
        db.commit()

        db.refresh(movement)

        return movement

    except Exception:
        db.rollback()
        raise


# -----------------------------------------
# CANCEL PURCHASE ORDER
# -----------------------------------------

def cancel_purchase_order(
    db: Session,
    organization_id: UUID,
    purchase_order_id: UUID
) -> PurchaseOrder:

    try:

        # 1. Lock the parent purchase order.
        order = db.scalar(
            select(PurchaseOrder)
            .where(
                PurchaseOrder.id == purchase_order_id,
                PurchaseOrder.organization_id == organization_id
            )
            .with_for_update()
        )

        if order is None:
            raise PurchaseOrderResourceNotFound(
                "Purchase order not found."
            )

        # 2. Validate the current state.
        if order.status not in (
            "ordered",
            "partially_received"
        ):
            raise InvalidPurchaseOrderState(
                "Only ordered or partially received "
                "purchase orders can be cancelled."
            )

        # 3. Lock all child items in deterministic order.
        items = db.scalars(
            select(PurchaseOrderItem)
            .where(
                PurchaseOrderItem.purchase_order_id == order.id,
                PurchaseOrderItem.organization_id == organization_id
            )
            .order_by(PurchaseOrderItem.id)
            .with_for_update()
        ).all()

        if not items:
            raise InvalidPurchaseOrderState(
                "Purchase order has no items."
            )

        # 4. Cancel all outstanding quantities.
        for item in items:

            remaining = (
                item.quantity
                - item.received_quantity
                - item.cancelled_quantity
            )

            if remaining < 0:
                raise InvalidPurchaseOrderState(
                    "Invalid purchase order item quantities."
                )

            item.cancelled_quantity += remaining

        # 5. Close the purchase order.
        order.status = "cancelled"

        # 6. Commit all item cancellations and order status together.
        db.commit()

        db.refresh(order)

        return order

    except Exception:
        db.rollback()
        raise


def get_purchase_orders(
    db: Session,
    organization_id: UUID
) -> list[PurchaseOrder]:

    return purchase_order_repository.get_all(
        db,
        organization_id
    )

def get_purchase_order(
    db: Session,
    organization_id: UUID,
    purchase_order_id: UUID
) -> PurchaseOrder | None:

    return purchase_order_repository.get_by_id(
        db,
        organization_id,
        purchase_order_id
    )