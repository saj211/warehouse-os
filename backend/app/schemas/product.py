from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class ProductCreate(BaseModel):

    sku: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None

    brand_id: UUID | None = None
    category_id: UUID | None = None

    purchase_price: Decimal = Field(ge=0)
    selling_price: Decimal = Field(ge=0)


class ProductUpdate(BaseModel):

    title: str | None = Field(default=None, max_length=200)
    description: str | None = None

    purchase_price: Decimal | None = Field(default=None, ge=0)
    selling_price: Decimal | None = Field(default=None, ge=0)

    brand_id: UUID | None = None
    category_id: UUID | None = None


class ProductResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sku: str
    title: str
    description: str | None = None
    brand_id: UUID | None = None
    category_id: UUID | None = None
    purchase_price: Decimal
    selling_price: Decimal
    is_active: bool
