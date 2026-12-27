import base64
import hashlib
import hmac
import json
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.woocommerce_connection import WooCommerceConnection
from backend.app.repositories.webhook_repository import create_webhook_event
from backend.app.tasks.webhook_tasks import process_woocommerce_event_task

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])
MAX_WEBHOOK_BYTES = 1_000_000


def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    expected = base64.b64encode(
        hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()
    ).decode("ascii")
    return hmac.compare_digest(expected, signature.strip())


@router.post("/woocommerce/{organization_id}/{connection_id}", status_code=status.HTTP_202_ACCEPTED)
async def receive_woocommerce_webhook(
    organization_id: UUID,
    connection_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    signature: str | None = Header(default=None, alias="X-WC-Webhook-Signature"),
    delivery_id: str | None = Header(default=None, alias="X-WC-Webhook-Delivery-ID"),
    event_type: str | None = Header(default=None, alias="X-WC-Webhook-Topic"),
):
    if not signature and (await request.body()).startswith(b"webhook_id="):
        return {"status": "pong"}  # WooCommerce's unsigned test request on webhook save
    if not signature or not delivery_id or not event_type:
        raise HTTPException(status_code=400, detail="Missing required WooCommerce webhook headers.")

    connection = db.scalar(select(WooCommerceConnection).where(
        WooCommerceConnection.id == connection_id,
        WooCommerceConnection.organization_id == organization_id,
        WooCommerceConnection.is_active.is_(True),
    ))
    if connection is None:
        raise HTTPException(status_code=404, detail="WooCommerce connection not found.")

    # Copy the secret before ending the SELECT transaction.
    secret = connection.webhook_secret
    db.rollback()

    raw_payload = await request.body()
    if len(raw_payload) > MAX_WEBHOOK_BYTES:
        raise HTTPException(status_code=413, detail="Webhook payload is too large.")
    if not verify_webhook_signature(raw_payload, signature, secret):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature.")
    try:
        payload = json.loads(raw_payload)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Invalid JSON payload.") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Webhook payload must be a JSON object.")

    try:
        event_id, created = create_webhook_event(
            db=db,
            organization_id=organization_id,
            connection_id=connection_id,
            external_event_id=delivery_id,
            event_type=event_type,
            payload=payload,
        )
        db.commit()  # Durable receipt before asynchronous processing.
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not persist webhook event.") from exc

    if event_id is None:
        raise HTTPException(status_code=500, detail="Webhook event could not be identified.")
    if not created:
        return {"status": "duplicate_delivery", "event_id": str(event_id), "queued": False}

    try:
        process_woocommerce_event_task.delay(str(event_id))
    except Exception as exc:
        # Event remains durably stored as received. A periodic dispatcher can retry it.
        raise HTTPException(
            status_code=503,
            detail="Webhook was saved but could not be queued; it is available for retry.",
        ) from exc

    return {"status": "accepted", "event_id": str(event_id), "queued": True}
