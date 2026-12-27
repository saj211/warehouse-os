import uuid

from datetime import datetime

from sqlalchemy import (
    String,
    DateTime,
    Text,
    ForeignKey,
    UniqueConstraint,
    Uuid,
    func,
    Boolean
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class Warehouse(Base):

    __tablename__ = "warehouses"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "code",
            name="uq_warehouse_organization_code"
        ),
        UniqueConstraint(
        "organization_id",
        "id",
        name="uq_warehouses_organization_id"
        )
    )


    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid()
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    code: Mapped[str] = mapped_column(
        String(50),
        nullable= False
    )

    address: Mapped[str] = mapped_column(
        Text,
        nullable= False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
