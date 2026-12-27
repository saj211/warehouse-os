from datetime import datetime, date
from uuid import UUID

from sqlalchemy import select, func, cast, Date, case
from sqlalchemy.orm import Session

from backend.app.models.inventory import Inventory
from backend.app.models.product import Product
from backend.app.models.warehouse import Warehouse
from backend.app.models.stock_movement import StockMovement
from backend.app.models.purchase_order import PurchaseOrder


# --------------------------------------------------
# INVENTORY SUMMARY
# --------------------------------------------------

def get_inventory_summary(
    db: Session,
    organization_id: UUID
) -> dict:

    statement = select(
        func.count(Inventory.id).label("total_records"),

        func.coalesce(
            func.sum(Inventory.quantity),
            0
        ).label("total_stock"),

        func.count(Inventory.id).filter(
            Inventory.quantity <= Inventory.minimum_stock
        ).label("low_stock_count"),

        func.count(
            func.distinct(Inventory.warehouse_id)
        ).label("warehouse_count")

    ).where(
        Inventory.organization_id == organization_id
    )

    result = db.execute(statement).one()

    return {
        "total_inventory_records": result.total_records,
        "total_stock_units": result.total_stock,
        "low_stock_count": result.low_stock_count,
        "warehouse_count": result.warehouse_count
    }


# --------------------------------------------------
# PRODUCT SUMMARY
# --------------------------------------------------

def get_product_summary(
    db: Session,
    organization_id: UUID
) -> dict:

    statement = select(
        func.count(Product.id).label("total_products"),

        func.count(Product.id).filter(
            Product.is_active.is_(True)
        ).label("active_products"),

        func.count(Product.id).filter(
            Product.is_active.is_(False)
        ).label("inactive_products")

    ).where(
        Product.organization_id == organization_id
    )

    result = db.execute(statement).one()

    return {
        "total_products": result.total_products,
        "active_products": result.active_products,
        "inactive_products": result.inactive_products
    }


# --------------------------------------------------
# LOW STOCK REPORT
# --------------------------------------------------

def get_low_stock_items(
    db: Session,
    organization_id: UUID,
    skip: int = 0,
    limit: int = 20
):

    statement = (
        select(Inventory)
        .where(
            Inventory.organization_id == organization_id,
            Inventory.quantity <= Inventory.minimum_stock
        )
        .order_by(
            Inventory.quantity.asc(),
            Inventory.id
        )
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()


# --------------------------------------------------
# STOCK MOVEMENT SUMMARY
# --------------------------------------------------

def get_stock_movement_summary(
    db: Session,
    organization_id: UUID,
    start_date: datetime,
    end_date: datetime
) -> dict:

    statement = select(
        func.coalesce(
            func.sum(
                case(
                    (
                        StockMovement.movement_type == "receipt",
                        StockMovement.quantity_change
                    ),
                    else_=0
                )
            ),
            0
        ).label("received"),

        func.coalesce(
            func.sum(
                case(
                    (
                        StockMovement.movement_type.in_(["sale", "issue"]),
                        -StockMovement.quantity_change
                    ),
                    else_=0
                )
            ),
            0
        ).label("issued"),

        func.count(StockMovement.id).label("movement_count"),

        func.count(StockMovement.id).filter(
            StockMovement.movement_type == "transfer_in"
        ).label("transfer_in_count"),

        func.count(StockMovement.id).filter(
            StockMovement.movement_type == "transfer_out"
        ).label("transfer_out_count")

    ).where(
        StockMovement.organization_id == organization_id,
        StockMovement.created_at >= start_date,
        StockMovement.created_at < end_date
    )

    result = db.execute(statement).one()

    return {
        "received_quantity": result.received,
        "issued_quantity": result.issued,
        "movement_count": result.movement_count,
        "transfer_in_count": result.transfer_in_count,
        "transfer_out_count": result.transfer_out_count
    }


# --------------------------------------------------
# PURCHASE ORDER SUMMARY
# --------------------------------------------------

def get_purchase_order_summary(
    db: Session,
    organization_id: UUID
) -> list[dict]:

    statement = (
        select(
            PurchaseOrder.status,
            func.count(PurchaseOrder.id).label("order_count")
        )
        .where(
            PurchaseOrder.organization_id == organization_id
        )
        .group_by(
            PurchaseOrder.status
        )
        .order_by(
            PurchaseOrder.status
        )
    )

    results = db.execute(statement).all()

    return [
        {
            "status": row.status,
            "order_count": row.order_count
        }
        for row in results
    ]


# --------------------------------------------------
# DAILY STOCK MOVEMENTS
# --------------------------------------------------

def get_daily_stock_movements(
    db: Session,
    organization_id: UUID,
    start_date: datetime,
    end_date: datetime
) -> list[dict]:

    movement_date = cast(
        StockMovement.created_at,
        Date
    )

    statement = (
        select(
            movement_date.label("movement_date"),

            func.coalesce(
                func.sum(
                    case(
                        (
                            StockMovement.movement_type == "receipt",
                            StockMovement.quantity_change
                        ),
                        else_=0
                    )
                ),
                0
            ).label("received"),

            func.coalesce(
                func.sum(
                    case(
                        (
                            StockMovement.movement_type.in_(["sale", "issue"]),
                            -StockMovement.quantity_change
                        ),
                        else_=0
                    )
                ),
                0
            ).label("issued")

        )
        .where(
            StockMovement.organization_id == organization_id,
            StockMovement.created_at >= start_date,
            StockMovement.created_at < end_date
        )
        .group_by(movement_date)
        .order_by(movement_date)
    )

    results = db.execute(statement).all()

    return [
        {
            "date": row.movement_date,
            "received": row.received,
            "issued": row.issued
        }
        for row in results
    ]
