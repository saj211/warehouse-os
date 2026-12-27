from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi import HTTPException

from backend.app.models.brand import Brand
from backend.app.models.category import Category
from backend.app.repositories import product_repository
from backend.app.models.product import Product
from backend.app.schemas.product import ProductCreate, ProductUpdate

def check_owned(db: Session, model, organization_id: UUID, item_id: UUID | None) -> None:
    """Stop one organization from referencing another's brand or category."""
    if item_id is None:
        return
    item = db.get(model, item_id)
    if item is None or item.organization_id != organization_id:
        raise HTTPException(404, f"{model.__name__} not found.")


def default_category_id(db: Session, organization_id: UUID) -> UUID:
    category = db.scalar(select(Category).where(
        Category.organization_id == organization_id, Category.name == "General"))
    if category is None:
        category = Category(organization_id=organization_id, name="General")
        db.add(category)
        db.flush()
    return category.id


def create_product(
    db: Session,
    organization_id: UUID,
    product_data: ProductCreate
) -> Product:

    check_owned(db, Brand, organization_id, product_data.brand_id)
    check_owned(db, Category, organization_id, product_data.category_id)

    product = Product(
        organization_id=organization_id,
        sku=product_data.sku,
        title=product_data.title,
        description=product_data.description,
        brand_id=product_data.brand_id,
        category_id=product_data.category_id or default_category_id(db, organization_id),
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

    return product_repository.get_all(
        db,
        organization_id,
        skip,
        limit
    )

def get_product_by_id(
    db: Session,
    organization_id: UUID,
    product_id: UUID
) -> Product | None:

    return product_repository.get_by_id(
        db,
        organization_id,
        product_id
    )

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

    # These columns are NOT NULL: ignore explicit nulls.
    update_data = {k: v for k, v in update_data.items()
                   if v is not None or k in ("description", "brand_id")}
    check_owned(db, Brand, organization_id, update_data.get("brand_id"))
    check_owned(db, Category, organization_id, update_data.get("category_id"))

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