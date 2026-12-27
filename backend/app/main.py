from fastapi import FastAPI

from backend.app.routers.product import router as product_router
from backend.app.routers.warehouse import router as warehouse_router
from backend.app.routers.inventory import router as inventory_router
from backend.app.routers.supplier import router as supplier_router
from backend.app.routers.purchase_order import (router as purchase_order_router)
from backend.app.routers.dashboard import router as dashboard_router
from backend.app.routers.webhook import router as webhook_router
from backend.app.routers.woocommerce import router as woocommerce_router
from backend.app.routers.health import router as health_router
from fastapi import Request
from fastapi.responses import JSONResponse

from backend.app.services.purchase_order_service import (
    InvalidPurchaseOrderState
)
from backend.app.core.logging_config import configure_logging

configure_logging()

app = FastAPI()


@app.exception_handler(InvalidPurchaseOrderState)
async def invalid_purchase_order_handler(
    request: Request,
    exc: InvalidPurchaseOrderState
):
    return JSONResponse(
        status_code=409,
        content={
            "detail": str(exc)
        }
    )



app.include_router(
    product_router,
    prefix="/api/v1"
)

app.include_router(
    warehouse_router,
    prefix="/api/v1"
)
app.include_router(
    inventory_router,
    prefix="/api/v1"
)
app.include_router(
    supplier_router,
    prefix="/api/v1"
)
app.include_router(
    purchase_order_router,
    prefix="/api/v1"
)
app.include_router(
    dashboard_router,
    prefix="/api/v1"
)


app.include_router(
    webhook_router,
    prefix="/api/v1",
)
app.include_router(
    woocommerce_router,
)
app.include_router(health_router)