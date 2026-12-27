from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Query
)

from sqlalchemy.orm import Session

from backend.app.core.database import get_db

from backend.app.schemas.inventory import (
    StockOperationRequest,
    StockTransferRequest,
    InventoryResponse,
    StockMovementResponse,
    MinimumStockUpdate,
)

from backend.app.services.inventory_service import (
    receive_stock,
    issue_stock,
    transfer_stock,
    get_inventory,
    get_inventory_by_id,
    get_stock_movements,
    InventoryResourceNotFound,
    InsufficientStock,
    InvalidTransfer
)


router = APIRouter(
    prefix="/organizations/{organization_id}/inventory",
    tags=["Inventory"]
)


# -----------------------------------------
# LIST INVENTORY
# -----------------------------------------

@router.get(
    "/",
    response_model=list[InventoryResponse]
)
def get_inventory_endpoint(
    organization_id: UUID,
    warehouse_id: UUID | None = Query(default=None),
    product_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db)
):

    return get_inventory(
        db,
        organization_id,
        warehouse_id,
        product_id
    )


# -----------------------------------------
# GET INVENTORY BY ID
# -----------------------------------------

@router.get(
    "/{inventory_id}",
    response_model=InventoryResponse
)
def get_inventory_by_id_endpoint(
    organization_id: UUID,
    inventory_id: UUID,
    db: Session = Depends(get_db)
):

    inventory = get_inventory_by_id(
        db,
        organization_id,
        inventory_id
    )

    if inventory is None:
        raise HTTPException(
            status_code=404,
            detail="Inventory not found"
        )

    return inventory


@router.patch("/{inventory_id}", response_model=InventoryResponse)
def set_minimum_stock_endpoint(
    organization_id: UUID,
    inventory_id: UUID,
    data: MinimumStockUpdate,
    db: Session = Depends(get_db)
):
    inventory = get_inventory_by_id(db, organization_id, inventory_id)
    if inventory is None:
        raise HTTPException(status_code=404, detail="Inventory not found")
    inventory.minimum_stock = data.minimum_stock
    db.commit()
    db.refresh(inventory)
    return inventory


# -----------------------------------------
# RECEIVE STOCK
# -----------------------------------------

@router.post(
    "/warehouses/{warehouse_id}/receive",
    response_model=StockMovementResponse,
    status_code=status.HTTP_201_CREATED
)
def receive_stock_endpoint(
    organization_id: UUID,
    warehouse_id: UUID,
    operation_data: StockOperationRequest,
    db: Session = Depends(get_db)
):

    try:
        return receive_stock(
            db,
            organization_id,
            warehouse_id,
            operation_data
        )

    except InventoryResourceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc


# -----------------------------------------
# ISSUE STOCK
# -----------------------------------------

@router.post(
    "/warehouses/{warehouse_id}/issue",
    response_model=StockMovementResponse,
    status_code=status.HTTP_201_CREATED
)
def issue_stock_endpoint(
    organization_id: UUID,
    warehouse_id: UUID,
    operation_data: StockOperationRequest,
    db: Session = Depends(get_db)
):

    try:
        return issue_stock(
            db,
            organization_id,
            warehouse_id,
            operation_data
        )

    except InventoryResourceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except InsufficientStock as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc


# -----------------------------------------
# TRANSFER STOCK
# -----------------------------------------

@router.post(
    "/transfer",
    response_model=list[StockMovementResponse],
    status_code=status.HTTP_201_CREATED
)
def transfer_stock_endpoint(
    organization_id: UUID,
    transfer_data: StockTransferRequest,
    db: Session = Depends(get_db)
):

    try:
        return transfer_stock(
            db,
            organization_id,
            transfer_data
        )

    except InventoryResourceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except InsufficientStock as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    except InvalidTransfer as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc


# -----------------------------------------
# MOVEMENT HISTORY
# -----------------------------------------

@router.get(
    "/{inventory_id}/movements",
    response_model=list[StockMovementResponse]
)
def get_stock_movements_endpoint(
    organization_id: UUID,
    inventory_id: UUID,
    db: Session = Depends(get_db)
):

    inventory = get_inventory_by_id(
        db,
        organization_id,
        inventory_id
    )

    if inventory is None:
        raise HTTPException(
            status_code=404,
            detail="Inventory not found"
        )

    return get_stock_movements(
        db,
        organization_id,
        inventory_id
    )
