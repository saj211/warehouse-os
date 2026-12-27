
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from sqlalchemy.orm import Session

from backend.app.core.database import get_db

from backend.app.schemas.warehouse import (
    WarehouseCreate,
    WarehouseUpdate,
    WarehouseResponse
)

from backend.app.services.warehouse_service import (
    create_warehouse,
    get_warehouses,
    get_warehouse_by_id,
    update_warehouse,
    deactivate_warehouse,
    WarehouseCodeConflict
)


router = APIRouter(
    prefix="/organizations/{organization_id}/warehouses",
    tags=["Warehouses"]
)


@router.post(
    "/",
    response_model=WarehouseResponse,
    status_code=status.HTTP_201_CREATED
)
def create_warehouse_endpoint(
    organization_id: UUID,
    warehouse_data: WarehouseCreate,
    db: Session = Depends(get_db)
):

    try:
        return create_warehouse(
            db,
            organization_id,
            warehouse_data
        )

    except WarehouseCodeConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        ) from exc


@router.get(
    "/",
    response_model=list[WarehouseResponse]
)
def get_warehouses_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db)
):

    return get_warehouses(
        db,
        organization_id
    )


@router.get(
    "/{warehouse_id}",
    response_model=WarehouseResponse
)
def get_warehouse_endpoint(
    organization_id: UUID,
    warehouse_id: UUID,
    db: Session = Depends(get_db)
):

    warehouse = get_warehouse_by_id(
        db,
        organization_id,
        warehouse_id
    )

    if warehouse is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found"
        )

    return warehouse


@router.patch(
    "/{warehouse_id}",
    response_model=WarehouseResponse
)
def update_warehouse_endpoint(
    organization_id: UUID,
    warehouse_id: UUID,
    warehouse_data: WarehouseUpdate,
    db: Session = Depends(get_db)
):

    try:
        warehouse = update_warehouse(
            db,
            organization_id,
            warehouse_id,
            warehouse_data
        )

    except WarehouseCodeConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        ) from exc

    if warehouse is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found"
        )

    return warehouse


@router.delete(
    "/{warehouse_id}",
    response_model=WarehouseResponse
)
def deactivate_warehouse_endpoint(
    organization_id: UUID,
    warehouse_id: UUID,
    db: Session = Depends(get_db)
):

    warehouse = deactivate_warehouse(
        db,
        organization_id,
        warehouse_id
    )

    if warehouse is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found"
        )

    return warehouse
