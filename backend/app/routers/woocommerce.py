from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy.orm import Session

from backend.app.core.database import get_db

from backend.app.services.woocommerce_sync_service import (
    synchronize_products,
    WooCommerceConnectionNotFound
)


router = APIRouter(
    prefix="/organizations/{organization_id}/woocommerce",
    tags=["WooCommerce"]
)


@router.get(
    "/connections/{connection_id}/products"
)
async def synchronize_products_endpoint(
    organization_id: UUID,
    connection_id: UUID,
    db: Session = Depends(get_db)
):

    try:

        products = await synchronize_products(
            db,
            organization_id,
            connection_id
        )

        return {
            "total": len(products),
            "products": products
        }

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