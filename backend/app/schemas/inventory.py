from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class StockOperationRequest(BaseModel):

    product_id: UUID

    quantity: Decimal = Field(
        gt=0,
        max_digits=14,
        decimal_places=3
    )

    reference_type: str | None = Field(
        default=None,
        max_length=30
    )

    reference_id: str | None = Field(
        default=None,
        max_length=100
    )

    notes: str | None = None


class StockTransferRequest(StockOperationRequest):

    source_warehouse_id: UUID
    destination_warehouse_id: UUID


class InventoryResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    product_id: UUID
    warehouse_id: UUID
    quantity: Decimal
    minimum_stock: Decimal
    updated_at: datetime


class StockMovementResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    inventory_id: UUID
    movement_type: str
    quantity_before: Decimal
    quantity_change: Decimal
    quantity_after: Decimal
    reference_type: str | None
    reference_id: str | None
    transfer_id: UUID | None
    notes: str | None
    created_at: datetime


class MinimumStockUpdate(BaseModel):
    minimum_stock: Decimal = Field(ge=0, max_digits=14, decimal_places=3)
