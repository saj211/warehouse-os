from datetime import datetime
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from sqlalchemy.orm import Session

from backend.app.core.database import get_db

from backend.app.schemas.dashboard import (
    InventoryDashboardResponse,
    ProductDashboardResponse,
    DashboardOverviewResponse,
    LowStockItemResponse,
    PurchaseOrderStatusSummary,
    StockMovementSummaryResponse,
    DailyStockMovementResponse
)

from backend.app.services.dashboard_service import (
    get_low_stock_report,
    get_inventory_dashboard,
    get_purchase_order_dashboard,
    get_stock_movement_dashboard,
    get_daily_movement_dashboard,
    get_dashboard_overview,
    get_product_dashboard
)


router = APIRouter(
    prefix="/organizations/{organization_id}/dashboard",
    tags=["Dashboard"]
)


# --------------------------------------------------
# COMPLETE DASHBOARD
# --------------------------------------------------

@router.get(
    "/overview",
    response_model=DashboardOverviewResponse
)
def dashboard_overview_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db)
):

    return get_dashboard_overview(
        db,
        organization_id
    )


# --------------------------------------------------
# INVENTORY SUMMARY
# --------------------------------------------------

@router.get(
    "/inventory",
    response_model=InventoryDashboardResponse
)
def inventory_dashboard_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db)
):

    return get_inventory_dashboard(
        db,
        organization_id
    )


# --------------------------------------------------
# PRODUCT SUMMARY
# --------------------------------------------------

@router.get(
    "/products",
    response_model=ProductDashboardResponse
)
def product_dashboard_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db)
):

    return get_product_dashboard(
        db,
        organization_id
    )


# --------------------------------------------------
# LOW STOCK REPORT
# --------------------------------------------------

@router.get(
    "/low-stock",
    response_model=list[LowStockItemResponse]
)
def low_stock_endpoint(
    organization_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):

    return get_low_stock_report(
        db,
        organization_id,
        skip,
        limit
    )


# --------------------------------------------------
# PURCHASE ORDER SUMMARY
# --------------------------------------------------

@router.get(
    "/purchase-orders",
    response_model=list[PurchaseOrderStatusSummary]
)
def purchase_order_dashboard_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db)
):

    return get_purchase_order_dashboard(
        db,
        organization_id
    )


# --------------------------------------------------
# STOCK MOVEMENT SUMMARY
# --------------------------------------------------

@router.get(
    "/stock-movements/summary",
    response_model=StockMovementSummaryResponse
)
def stock_movement_summary_endpoint(
    organization_id: UUID,
    start_date: datetime,
    end_date: datetime,
    db: Session = Depends(get_db)
):

    if start_date >= end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date must be earlier than end_date."
        )

    if start_date.tzinfo is None or end_date.tzinfo is None:
        raise HTTPException(
            status_code=422,
            detail="Dates must include timezone information."
        )

    return get_stock_movement_dashboard(
        db,
        organization_id,
        start_date,
        end_date
    )


# --------------------------------------------------
# DAILY STOCK MOVEMENTS
# --------------------------------------------------

@router.get(
    "/stock-movements/daily",
    response_model=list[DailyStockMovementResponse]
)
def daily_stock_movement_endpoint(
    organization_id: UUID,
    start_date: datetime,
    end_date: datetime,
    db: Session = Depends(get_db)
):

    if start_date >= end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date must be earlier than end_date."
        )

    if start_date.tzinfo is None or end_date.tzinfo is None:
        raise HTTPException(
            status_code=422,
            detail="Dates must include timezone information."
        )

    return get_daily_movement_dashboard(
        db,
        organization_id,
        start_date,
        end_date
    )
