from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from backend.app import models  # noqa: F401  (registers every table)
from backend.app.api.deps import require_member
from backend.app.core.config import settings
from backend.app.core.logging_config import configure_logging
from backend.app.routers import (assistant, auth, dashboard, health, inventory, product,
                                 purchase_order, supplier, warehouse, webhook, woocommerce)
from backend.app.services.purchase_order_service import InvalidPurchaseOrderState

configure_logging()
app = FastAPI(title=settings.app_name)

if settings.cors_origins:
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(InvalidPurchaseOrderState)
async def invalid_purchase_order_handler(request: Request, exc: InvalidPurchaseOrderState):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(IntegrityError)
async def integrity_handler(request: Request, exc: IntegrityError):
    # Duplicate SKU / code / PO number and similar: a clear 409 instead of a crash.
    return JSONResponse(status_code=409, content={
        "detail": "That value already exists or refers to something that doesn't."})


# Public: sign-in, health checks, and webhooks (which verify their own signature).
app.include_router(auth.router, prefix="/api/v1")
app.include_router(webhook.router, prefix="/api/v1")
app.include_router(health.router)

# Everything scoped to an organization requires a signed-in member.
protected = [Depends(require_member)]
for module in (product, warehouse, inventory, supplier, purchase_order, dashboard, assistant):
    app.include_router(module.router, prefix="/api/v1", dependencies=protected)
app.include_router(woocommerce.router, dependencies=protected)  # already has /api/v1
