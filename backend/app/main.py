from fastapi import FastAPI

from backend.app.routers.product import router as product_router
from backend.app.routers.warehouse import router as warehouse_router
from backend.app.routers.inventory import router as inventory_router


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