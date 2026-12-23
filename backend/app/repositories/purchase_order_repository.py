from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.purchase_order import PurchaseOrder


def get_by_id(
    db: Session,
    organization_id: UUID,
    purchase_order_id: UUID
) -> PurchaseOrder | None:

    statement = select(PurchaseOrder).where(
        PurchaseOrder.id == purchase_order_id,
        PurchaseOrder.organization_id == organization_id
    )

    return db.scalar(statement)


def get_all(
    db: Session,
    organization_id: UUID
) -> list[PurchaseOrder]:

    statement = (
        select(PurchaseOrder)
        .where(
            PurchaseOrder.organization_id == organization_id
        )
        .order_by(PurchaseOrder.created_at.desc())
    )

    return db.scalars(statement).all()