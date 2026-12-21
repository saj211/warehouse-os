from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.app.models.supplier import Supplier

from backend.app.schemas.supplier import (
    SupplierCreate,
    SupplierUpdate
)


class SupplierCodeConflict(Exception):
    """Supplier code already exists in this organization."""


def commit_supplier(db: Session) -> None:

    try:
        db.commit()

    except IntegrityError as exc:

        db.rollback()

        constraint_name = getattr(
            getattr(exc.orig, "diag", None),
            "constraint_name",
            None
        )

        if constraint_name == "uq_supplier_organization_code":

            raise SupplierCodeConflict(
                "This supplier code already exists in this organization."
            ) from exc

        raise


def create_supplier(
    db: Session,
    organization_id: UUID,
    supplier_data: SupplierCreate
) -> Supplier:

    supplier = Supplier(
        organization_id=organization_id,
        code=supplier_data.code,
        name=supplier_data.name,
        contact_person=supplier_data.contact_person,
        email=supplier_data.email,
        phone=supplier_data.phone,
        address=supplier_data.address,
        notes=supplier_data.notes
    )

    db.add(supplier)

    commit_supplier(db)

    db.refresh(supplier)

    return supplier


def get_suppliers(
    db: Session,
    organization_id: UUID
) -> list[Supplier]:

    statement = (
        select(Supplier)
        .where(
            Supplier.organization_id == organization_id,
            Supplier.is_active.is_(True)
        )
        .order_by(Supplier.name)
    )

    return db.scalars(statement).all()


def get_supplier_by_id(
    db: Session,
    organization_id: UUID,
    supplier_id: UUID
) -> Supplier | None:

    statement = select(Supplier).where(
        Supplier.id == supplier_id,
        Supplier.organization_id == organization_id
    )

    return db.scalars(statement).first()


def update_supplier(
    db: Session,
    organization_id: UUID,
    supplier_id: UUID,
    supplier_data: SupplierUpdate
) -> Supplier | None:

    supplier = get_supplier_by_id(
        db,
        organization_id,
        supplier_id
    )

    if supplier is None:
        return None

    update_data = supplier_data.model_dump(
        exclude_unset=True
    )

    if not update_data:
        return supplier

    for field, value in update_data.items():

        setattr(supplier, field, value)

    commit_supplier(db)

    db.refresh(supplier)

    return supplier


def deactivate_supplier(
    db: Session,
    organization_id: UUID,
    supplier_id: UUID
) -> Supplier | None:

    supplier = get_supplier_by_id(
        db,
        organization_id,
        supplier_id
    )

    if supplier is None:
        return None

    supplier.is_active = False

    commit_supplier(db)

    db.refresh(supplier)

    return supplier
