from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl, ConfigDict


class WooCommerceConnectionCreate(BaseModel):
    store_url: HttpUrl

    consumer_key: str = Field(min_length=10)
    consumer_secret: str = Field(min_length=10)

    default_warehouse_id: UUID


class WooCommerceConnectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    store_url: str
    default_warehouse_id: UUID
    is_active: bool
    created_at: datetime