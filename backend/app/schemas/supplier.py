from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class SupplierCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    code: str = Field(
        min_length=1,
        max_length=50
    )

    name: str = Field(
        min_length=1,
        max_length=200
    )

    contact_person: str | None = Field(
        default=None,
        max_length=150
    )

    email: str | None = Field(
        default=None,
        max_length=255
    )

    phone: str | None = Field(
        default=None,
        max_length=30
    )

    address: str | None = None

    notes: str | None = None


class SupplierUpdate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True
    )

    code: str | None = Field(
        default=None,
        min_length=1,
        max_length=50
    )

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=200
    )

    contact_person: str | None = Field(
        default=None,
        max_length=150
    )

    email: str | None = Field(
        default=None,
        max_length=255
    )

    phone: str | None = Field(
        default=None,
        max_length=30
    )

    address: str | None = None

    notes: str | None = None

    @field_validator("code", "name")
    @classmethod
    def reject_null_required_fields(cls, value):

        if value is None:
            raise ValueError(
                "This field cannot be null"
            )

        return value


class SupplierResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: UUID
    organization_id: UUID

    code: str
    name: str

    contact_person: str | None
    email: str | None
    phone: str | None

    address: str | None
    notes: str | None

    is_active: bool
    created_at: datetime
