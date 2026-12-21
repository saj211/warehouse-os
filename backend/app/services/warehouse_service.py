
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.app.models.warehouse import Warehouse
from backend.app.schemas.warehouse import (
    WarehouseCreate,
    WarehouseUpdate
)


class WarehouseCodeConflict(Exception):
    """Raised when a warehouse code already exists in an organization."""


def commit_warehouse(db: Session) -> None:
    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()

        constraint_name = getattr(
            getattr(exc.orig, "diag", None),
            "constraint_name",
            None
        )

        if constraint_name == "uq_warehouse_organization_name":
            raise WarehouseCodeConflict(
                "This warehouse code already exists in this organization."
            ) from exc

        raise


def create_warehouse(
    db: Session,
    organization_id: UUID,
    warehouse_data: WarehouseCreate
) -> Warehouse:

    warehouse = Warehouse(
        organization_id=organization_id,
        name=warehouse_data.name,
        code=warehouse_data.code,
        address=warehouse_data.address,
        description=warehouse_data.description
    )

    db.add(warehouse)
    commit_warehouse(db)
    db.refresh(warehouse)

    return warehouse


def get_warehouses(
    db: Session,
    organization_id: UUID
) -> list[Warehouse]:

    statement = select(Warehouse).where(
        Warehouse.organization_id == organization_id,
        Warehouse.is_active.is_(True)
    ).order_by(Warehouse.name)

    result = db.scalars(statement).all()

    return result


def get_warehouse_by_id(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID
) -> Warehouse | None:

    statement = select(Warehouse).where(
        Warehouse.id == warehouse_id,
        Warehouse.organization_id == organization_id
    )

    return db.scalars(statement).first()


def update_warehouse(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID,
    warehouse_data: WarehouseUpdate
) -> Warehouse | None:

    warehouse = get_warehouse_by_id(
        db,
        organization_id,
        warehouse_id
    )

    if warehouse is None:
        return None

    update_data = warehouse_data.model_dump(
        exclude_unset=True
    )

    if not update_data:
        return warehouse

    for field, value in update_data.items():
        setattr(warehouse, field, value)

    commit_warehouse(db)
    db.refresh(warehouse)

    return warehouse


def deactivate_warehouse(
    db: Session,
    organization_id: UUID,
    warehouse_id: UUID
) -> Warehouse | None:

    warehouse = get_warehouse_by_id(
        db,
        organization_id,
        warehouse_id
    )

    if warehouse is None:
        return None

    warehouse.is_active = False

    commit_warehouse(db)
    db.refresh(warehouse)

    return warehouse
