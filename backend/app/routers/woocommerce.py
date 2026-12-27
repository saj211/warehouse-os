from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from sqlalchemy.orm import Session

from backend.app.core.database import get_db

from backend.app.schemas.woocommerce import (
    WooCommerceConnectionCreate,
    WooCommerceConnectionResponse,
    WooCommerceConnectionCreated,
)

from backend.app.services.woocommerce_sync_service import (
    create_connection,
    list_connections,
    synchronize_products,
    InvalidWooCommerceCredentials,
    InvalidDefaultWarehouse,
    WooCommerceConnectionNotFound
)


router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}/woocommerce",
    tags=["WooCommerce"]
)


@router.post(
    "/connections",
    response_model=WooCommerceConnectionCreated,
    status_code=status.HTTP_201_CREATED
)
async def create_connection_endpoint(
    organization_id: UUID,
    connection_data: WooCommerceConnectionCreate,
    db: Session = Depends(get_db)
):
    try:
        connection = await create_connection(
            db,
            organization_id,
            connection_data
        )
        created = WooCommerceConnectionCreated.model_validate(connection)
        created.webhook_path = f"/api/v1/webhooks/woocommerce/{organization_id}/{connection.id}"
        return created

    except InvalidDefaultWarehouse as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except InvalidWooCommerceCredentials as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc


@router.get(
    "/connections",
    response_model=list[WooCommerceConnectionResponse]
)
def list_connections_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db)
):
    return list_connections(
        db,
        organization_id
    )


@router.post(
    "/connections/{connection_id}/sync"
)
async def synchronize_products_endpoint(
    organization_id: UUID,
    connection_id: UUID,
    db: Session = Depends(get_db)
):
    try:
        return await synchronize_products(
            db,
            organization_id,
            connection_id
        )

    except WooCommerceConnectionNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="WooCommerce synchronization failed."
        ) from exc