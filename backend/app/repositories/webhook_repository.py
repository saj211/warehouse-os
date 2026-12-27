from uuid import UUID
from sqlalchemy import select, update, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.app.models.webhook_event import WebhookEvent
from backend.app.models.external_product_mapping import ExternalProductMapping


def get_product_mapping(db: Session, organization_id: UUID, connection_id: UUID, external_product_id: str):
    return db.scalar(select(ExternalProductMapping).where(
        ExternalProductMapping.organization_id == organization_id,
        ExternalProductMapping.connection_id == connection_id,
        ExternalProductMapping.external_product_id == external_product_id,
    ))


def create_webhook_event(
    db: Session, organization_id: UUID, connection_id: UUID,
    external_event_id: str, event_type: str, payload: dict,
) -> tuple[UUID | None, bool]:
    """Return (event_id, created). Existing delivery IDs are not reinserted."""
    statement = (
        insert(WebhookEvent)
        .values(
            organization_id=organization_id,
            connection_id=connection_id,
            external_event_id=external_event_id,
            event_type=event_type,
            status="received",
            payload=payload,
        )
        .on_conflict_do_nothing(constraint="uq_webhook_connection_event")
        .returning(WebhookEvent.id)
    )
    event_id = db.execute(statement).scalar_one_or_none()
    if event_id is not None:
        return event_id, True

    existing_id = db.scalar(select(WebhookEvent.id).where(
        WebhookEvent.connection_id == connection_id,
        WebhookEvent.external_event_id == external_event_id,
    ))
    return existing_id, False


def mark_webhook_processed(db: Session, event_id: UUID) -> None:
    db.execute(update(WebhookEvent).where(WebhookEvent.id == event_id).values(
        status="processed", processed_at=func.now(), last_error=None, locked_at=None,
    ))
