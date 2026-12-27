from decimal import Decimal
from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class InventoryDashboardResponse(BaseModel):

    total_inventory_records: int
    total_stock_units: Decimal
    low_stock_count: int
    warehouse_count: int


class ProductDashboardResponse(BaseModel):

    total_products: int
    active_products: int
    inactive_products: int


class DashboardOverviewResponse(BaseModel):

    inventory: InventoryDashboardResponse
    purchases: list["PurchaseOrderStatusSummary"]
    products: ProductDashboardResponse


class LowStockItemResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    warehouse_id: UUID
    quantity: Decimal
    minimum_stock: Decimal


class PurchaseOrderStatusSummary(BaseModel):

    status: str
    order_count: int


class StockMovementSummaryResponse(BaseModel):

    received_quantity: Decimal
    issued_quantity: Decimal
    movement_count: int
    transfer_in_count: int
    transfer_out_count: int


class DailyStockMovementResponse(BaseModel):

    date: date
    received: Decimal
    issued: Decimal
