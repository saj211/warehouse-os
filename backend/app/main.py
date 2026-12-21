from fastapi import FastAPI

from backend.app.routers.product import router as product_router
from backend.app.routers.warehouse import router as warehouse_router
from backend.app.routers.inventory import router as inventory_router
from backend.app.routers.supplier import router as supplier_router
from backend.app.routers.purchase_order import (
    router as purchase_order_router
)


app = FastAPI()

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