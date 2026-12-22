from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Query
)


from backend.app.services.purchase_order_service import (
    get_purchase_orders)

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.database import get_db

from backend.app.models.purchase_order import PurchaseOrder

from backend.app.schemas.product import (ProductResponse)

from backend.app.services.product_service import (get_products)

from backend.app.schemas.purchase_order import (
    PurchaseOrderCreate,
    PurchaseOrderResponse,
    PurchaseOrderReceiveRequest,

)

from backend.app.services.purchase_order_service import (
    create_purchase_order,
    submit_purchase_order,
    receive_purchase_order_item,
    cancel_purchase_order, 
    PurchaseOrderResourceNotFound,
    InvalidPurchaseOrderState,
    InvalidReceipt
)


router = APIRouter(
    prefix="/organizations/{organization_id}/purchase-orders",
    tags=["Purchase Orders"]
)


@router.post(
    "/",
    response_model=PurchaseOrderResponse,
    status_code=status.HTTP_201_CREATED
)
def create_purchase_order_endpoint(
    organization_id: UUID,
    order_data: PurchaseOrderCreate,
    db: Session = Depends(get_db)
):

    try:
        return create_purchase_order(
            db,
            organization_id,
            order_data
        )

    except PurchaseOrderResourceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except InvalidReceipt as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc


@router.get(
    "/",
    response_model=list[PurchaseOrderResponse]
)
def get_purchase_orders_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db)
):

    return get_purchase_orders(
        db,
        organization_id
    )


@router.get(
    "/{purchase_order_id}",
    response_model=PurchaseOrderResponse
)
def get_purchase_order_endpoint(
    organization_id: UUID,
    purchase_order_id: UUID,
    db: Session = Depends(get_db)
):

    order = db.scalar(
        select(PurchaseOrder).where(
            PurchaseOrder.id == purchase_order_id,
            PurchaseOrder.organization_id == organization_id
        )
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Purchase order not found."
        )

    return order


@router.post(
    "/{purchase_order_id}/submit",
    response_model=PurchaseOrderResponse
)
def submit_purchase_order_endpoint(
    organization_id: UUID,
    purchase_order_id: UUID,
    db: Session = Depends(get_db)
):

    try:
        return submit_purchase_order(
            db,
            organization_id,
            purchase_order_id
        )

    except PurchaseOrderResourceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except InvalidPurchaseOrderState as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc


@router.post(
    "/{purchase_order_id}/items/{item_id}/receive",
    status_code=status.HTTP_201_CREATED
)
def receive_purchase_order_item_endpoint(
    organization_id: UUID,
    purchase_order_id: UUID,
    item_id: UUID,
    receive_data: PurchaseOrderReceiveRequest,
    db: Session = Depends(get_db)
):

    try:
        movement = receive_purchase_order_item(
            db,
            organization_id,
            purchase_order_id,
            item_id,
            receive_data.quantity
        )

        return {
            "message": "Stock received successfully.",
            "movement_id": movement.id,
            "inventory_id": movement.inventory_id,
            "quantity_received": movement.quantity_change,
            "quantity_after": movement.quantity_after
        }

    except PurchaseOrderResourceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except InvalidPurchaseOrderState as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    except InvalidReceipt as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc



@router.post(
    "/{purchase_order_id}/cancel",
    response_model=PurchaseOrderResponse
)
def cancel_purchase_order_endpoint(
    organization_id: UUID,
    purchase_order_id: UUID,
    db: Session = Depends(get_db)
):

    try:

        return cancel_purchase_order(
            db,
            organization_id,
            purchase_order_id
        )

    except PurchaseOrderResourceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except InvalidPurchaseOrderState as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc


@router.get(
    "/",
    response_model=list[ProductResponse]
)
def list_products_endpoint(
    organization_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):

    return get_products(
        db,
        organization_id,
        skip,
        limit
    )