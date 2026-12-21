from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from sqlalchemy.orm import Session

from backend.app.core.database import get_db

from backend.app.schemas.supplier import (
    SupplierCreate,
    SupplierUpdate,
    SupplierResponse
)

from backend.app.services.supplier_service import (
    create_supplier,
    get_suppliers,
    get_supplier_by_id,
    update_supplier,
    deactivate_supplier,
    SupplierCodeConflict
)


router = APIRouter(
    prefix="/organizations/{organization_id}/suppliers",
    tags=["Suppliers"]
)


# CREATE SUPPLIER
@router.post(
    "/",
    response_model=SupplierResponse,
    status_code=status.HTTP_201_CREATED
)
def create_supplier_endpoint(
    organization_id: UUID,
    supplier_data: SupplierCreate,
    db: Session = Depends(get_db)
):

    try:
        return create_supplier(
            db,
            organization_id,
            supplier_data
        )

    except SupplierCodeConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        ) from exc


# LIST SUPPLIERS
@router.get(
    "/",
    response_model=list[SupplierResponse]
)
def get_suppliers_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db)
):

    return get_suppliers(
        db,
        organization_id
    )


# GET SUPPLIER BY ID
@router.get(
    "/{supplier_id}",
    response_model=SupplierResponse
)
def get_supplier_endpoint(
    organization_id: UUID,
    supplier_id: UUID,
    db: Session = Depends(get_db)
):

    supplier = get_supplier_by_id(
        db,
        organization_id,
        supplier_id
    )

    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found"
        )

    return supplier


# UPDATE SUPPLIER
@router.patch(
    "/{supplier_id}",
    response_model=SupplierResponse
)
def update_supplier_endpoint(
    organization_id: UUID,
    supplier_id: UUID,
    supplier_data: SupplierUpdate,
    db: Session = Depends(get_db)
):

    try:
        supplier = update_supplier(
            db,
            organization_id,
            supplier_id,
            supplier_data
        )

    except SupplierCodeConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        ) from exc

    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found"
        )

    return supplier


# DEACTIVATE SUPPLIER
@router.delete(
    "/{supplier_id}",
    response_model=SupplierResponse
)
def deactivate_supplier_endpoint(
    organization_id: UUID,
    supplier_id: UUID,
    db: Session = Depends(get_db)
):

    supplier = deactivate_supplier(
        db,
        organization_id,
        supplier_id
    )

    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found"
        )

    return supplier
