from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.repositories import dashboard_repository


def get_inventory_dashboard(
    db: Session,
    organization_id: UUID
) -> dict:

    return dashboard_repository.get_inventory_summary(
        db,
        organization_id
    )


def get_low_stock_report(
    db: Session,
    organization_id: UUID,
    skip: int = 0,
    limit: int = 20
):

    return dashboard_repository.get_low_stock_items(
        db,
        organization_id,
        skip,
        limit
    )


def get_purchase_order_dashboard(
    db: Session,
    organization_id: UUID
):

    return dashboard_repository.get_purchase_order_summary(
        db,
        organization_id
    )


def get_stock_movement_dashboard(
    db: Session,
    organization_id: UUID,
    start_date: datetime,
    end_date: datetime
):

    return dashboard_repository.get_stock_movement_summary(
        db,
        organization_id,
        start_date,
        end_date
    )


def get_daily_movement_dashboard(
    db: Session,
    organization_id: UUID,
    start_date: datetime,
    end_date: datetime
):

    return dashboard_repository.get_daily_stock_movements(
        db,
        organization_id,
        start_date,
        end_date
    )


def get_dashboard_overview(
    db: Session,
    organization_id: UUID
) -> dict:

    inventory = get_inventory_dashboard(
        db,
        organization_id
    )

    purchases = get_purchase_order_dashboard(
        db,
        organization_id
    )

    products = dashboard_repository.get_product_summary(
        db,
        organization_id
    )

    return {
        "inventory": inventory,
        "purchases": purchases,
        "products": products
    }

def get_product_dashboard(
    db: Session,
    organization_id: UUID
):
    return dashboard_repository.get_product_summary(
        db,
        organization_id
    )
