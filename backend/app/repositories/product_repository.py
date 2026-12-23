from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.product import Product


def get_by_id(
    db: Session,
    organization_id: UUID,
    product_id: UUID
) -> Product | None:

    statement = select(Product).where(
        Product.id == product_id,
        Product.organization_id == organization_id
    )

    return db.scalar(statement)


def get_all(
    db: Session,
    organization_id: UUID,
    skip: int = 0,
    limit: int = 20
) -> list[Product]:

    statement = (
        select(Product)
        .where(
            Product.organization_id == organization_id
        )
        .order_by(
            Product.created_at.desc(),
            Product.id
        )
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()


def get_by_sku(
    db: Session,
    organization_id: UUID,
    sku: str
) -> Product | None:

    statement = select(Product).where(
        Product.organization_id == organization_id,
        Product.sku == sku
    )

    return db.scalar(statement)


def count_all(
    db: Session,
    organization_id: UUID
) -> int:

    from sqlalchemy import func

    statement = select(func.count(Product.id)).where(
        Product.organization_id == organization_id
    )

    return db.scalar(statement) or 0