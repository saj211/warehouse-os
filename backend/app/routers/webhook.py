import json
import base64
import hashlib
import hmac

from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Header,
    status
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.database import get_db

from backend.app.models.woocommerce_connection import WooCommerceConnection

from backend.app.services.webhook_service import (
    process_woocommerce_order,
    InvalidWebhookOrder
)

from backend.app.services.inventory_service import (
    InsufficientStock,
    InventoryResourceNotFound
)


router = APIRouter(
    prefix="/webhooks",
    tags=["Webhooks"]
)


def verify_webhook_signature(
    payload: bytes,
    signature: str,
    secret: str
) -> bool:

    expected_signature = base64.b64encode(
        hmac.new(
            secret.encode("utf-8"),
            payload,
            hashlib.sha256
        ).digest()
    ).decode("utf-8")

    return hmac.compare_digest(
        expected_signature,
        signature
    )


@router.post(
    "/woocommerce/{organization_id}/{connection_id}"
)
async def receive_woocommerce_webhook(
    organization_id: UUID,
    connection_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    signature: str | None = Header(
        default=None,
        alias="X-WC-Webhook-Signature"
    ),
    delivery_id: str | None = Header(
        default=None,
        alias="X-WC-Webhook-Delivery-ID"
    ),
    event_type: str | None = Header(
        default=None,
        alias="X-WC-Webhook-Topic"
    )
):

    if not signature or not delivery_id or not event_type:
        raise HTTPException(
            status_code=400,
            detail="Missing required WooCommerce webhook headers."
        )

    # Retrieve the connection within the organization.
    connection = db.scalar(
        select(WooCommerceConnection).where(
            WooCommerceConnection.id == connection_id,
            WooCommerceConnection.organization_id == organization_id,
            WooCommerceConnection.is_active.is_(True)
        )
    )

    if connection is None:
        raise HTTPException(
            status_code=404,
            detail="WooCommerce connection not found."
        )

    # Capture primitive values before the service rolls back
    # the read transaction.
    secret = connection.webhook_secret
    warehouse_id = connection.default_warehouse_id

    raw_payload = await request.body()

    # Authenticate the exact raw request body.
    if not verify_webhook_signature(
        raw_payload,
        signature,
        secret
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature."
        )

    try:
        payload = json.loads(raw_payload)

    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload."
        )

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=400,
            detail="Webhook payload must be a JSON object."
        )

    try:
        return process_woocommerce_order(
            db=db,
            organization_id=organization_id,
            connection_id=connection_id,
            warehouse_id=warehouse_id,
            delivery_id=delivery_id,
            event_type=event_type,
            payload=payload
        )

    except InvalidWebhookOrder as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc

    except InsufficientStock as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    except InventoryResourceNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Webhook processing failed."
        ) from exc
