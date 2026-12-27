
from uuid import UUID
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PurchaseOrderItemCreate(BaseModel):

    product_id: UUID

    quantity: Decimal = Field(
        gt=0,
        max_digits=14,
        decimal_places=3
    )

    unit_cost: Decimal = Field(
        ge=0,
        max_digits=14,
        decimal_places=2
    )


class PurchaseOrderCreate(BaseModel):

    supplier_id: UUID
    warehouse_id: UUID

    po_number: str = Field(
        min_length=1,
        max_length=50
    )

    notes: str | None = None

    items: list[PurchaseOrderItemCreate] = Field(
        min_length=1
    )


class PurchaseOrderItemResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    quantity: Decimal
    received_quantity: Decimal
    unit_cost: Decimal
    cancelled_quantity: Decimal


class PurchaseOrderResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    supplier_id: UUID
    warehouse_id: UUID

    po_number: str
    status: str
    notes: str | None
    created_at: datetime

    items: list[PurchaseOrderItemResponse]


class PurchaseOrderReceiveRequest(BaseModel):

    quantity: Decimal = Field(
        gt=0,
        max_digits=14,
        decimal_places=3
    )


