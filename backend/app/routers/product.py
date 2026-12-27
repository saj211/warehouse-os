from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Query
)

from sqlalchemy.orm import Session

from backend.app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    ProductResponse
)

from backend.app.services.product_service import (
    create_product,
    get_products,
    get_product_by_id,
    update_product,
    deactivate_product
)

from backend.app.core.database import get_db

router = APIRouter(
    prefix="/organizations/{organization_id}/products",
    tags=["Products"]
)


# CREATE PRODUCT
@router.post(
    "/",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED
)
def create_product_endpoint(
    organization_id: UUID,
    product_data: ProductCreate,
    db: Session = Depends(get_db)
):

    return create_product(
        db,
        organization_id,
        product_data
    )


# GET ALL PRODUCTS
@router.get(
    "/",
    response_model=list[ProductResponse]
)
def list_products_endpoint(
    organization_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db)
):

    return get_products(
        db,
        organization_id,
        skip,
        limit
    )


# GET ONE PRODUCT
@router.get(
    "/{product_id}",
    response_model=ProductResponse
)
def get_product_endpoint(
    organization_id: UUID,
    product_id: UUID,
    db: Session = Depends(get_db)
):

    product = get_product_by_id(
        db,
        organization_id,
        product_id
    )

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

    return product


# UPDATE PRODUCT
@router.patch(
    "/{product_id}",
    response_model=ProductResponse
)
def update_product_endpoint(
    organization_id: UUID,
    product_id: UUID,
    product_data: ProductUpdate,
    db: Session = Depends(get_db)
):

    product = update_product(
        db,
        organization_id,
        product_id,
        product_data
    )

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

    return product


# DEACTIVATE PRODUCT
@router.delete(
    "/{product_id}",
    response_model=ProductResponse
)
def deactivate_product_endpoint(
    organization_id: UUID,
    product_id: UUID,
    db: Session = Depends(get_db)
):

    product = deactivate_product(
        db,
        organization_id,
        product_id
    )

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

    return product
