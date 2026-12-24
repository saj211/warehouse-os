from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.app.models.webhook_event import WebhookEvent
from backend.app.models.woocommerce_connection import WooCommerceConnection
from backend.app.models.external_product_mapping import ExternalProductMapping


def get_active_connection(
    db: Session,
    connection_id: UUID
) -> WooCommerceConnection | None:

    statement = select(WooCommerceConnection).where(
        WooCommerceConnection.id == connection_id,
        WooCommerceConnection.is_active.is_(True)
    )

    return db.scalar(statement)


def get_product_mapping(
    db: Session,
    organization_id: UUID,
    connection_id: UUID,
    external_product_id: str
) -> ExternalProductMapping | None:

    statement = select(ExternalProductMapping).where(
        ExternalProductMapping.organization_id == organization_id,
        ExternalProductMapping.connection_id == connection_id,
        ExternalProductMapping.external_product_id == external_product_id
    )

    return db.scalar(statement)


def claim_webhook_event(
    db: Session,
    organization_id: UUID,
    connection_id: UUID,
    external_event_id: str,
    event_type: str,
    payload: dict
) -> UUID | None:

    statement = (
        insert(WebhookEvent)
        .values(
            organization_id=organization_id,
            connection_id=connection_id,
            external_event_id=external_event_id,
            event_type=event_type,
            status="received",
            payload=payload
        )
        .on_conflict_do_nothing(
            constraint="uq_webhook_connection_event"
        )
        .returning(WebhookEvent.id)
    )

    return db.execute(statement).scalar_one_or_none()


def mark_webhook_processed(
    db: Session,
    event_id: UUID
) -> None:

    from sqlalchemy import func

    statement = (
        update(WebhookEvent)
        .where(WebhookEvent.id == event_id)
        .values(
            status="processed",
            processed_at=func.now()
        )
    )

    db.execute(statement)
