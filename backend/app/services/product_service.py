from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.product import Product
from backend.app.schemas.product import ProductCreate, ProductUpdate

def create_product(
    db: Session,
    organization_id: UUID,
    product_data: ProductCreate
) -> Product:

    product = Product(
        organization_id=organization_id,
        sku=product_data.sku,
        title=product_data.title,
        description=product_data.description,
        brand_id=product_data.brand_id,
        category_id=product_data.category_id,
        purchase_price=product_data.purchase_price,
        selling_price=product_data.selling_price
    )

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


def get_products(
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
        .order_by(Product.created_at.desc(), Product.id)
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(statement).all()

def get_product_by_id(
    db: Session,
    organization_id: UUID,
    product_id: UUID
) -> Product | None:
    statement = select(Product).where(
        Product.id == product_id,
        Product.organization_id == organization_id
    )

    return db.scalars(statement).first()


def update_product(
    db: Session,
    organization_id: UUID,
    product_id: UUID,
    product_data: ProductUpdate
) -> Product | None:
    product = get_product_by_id(
        db,
        organization_id,
        product_id
    )

    if product is None:
        return None

    update_data = product_data.model_dump(
        exclude_unset=True
    )

    for field, value in update_data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)

    return product


def deactivate_product(
    db: Session,
    organization_id: UUID,
    product_id: UUID
):
    product = get_product_by_id(
        db,
        organization_id,
        product_id
    )

    if product is None:
        return None

    product.is_active = False

    db.commit()
    db.refresh(product)

    return product